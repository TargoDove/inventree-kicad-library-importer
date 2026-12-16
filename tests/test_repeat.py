"""Scenarios shared by the plugin provider and future adapters."""

import unittest

try:
    from django.apps import apps
except ImportError:
    raise unittest.SkipTest("Needs Django") from None
if not apps.ready:
    raise unittest.SkipTest("Needs InvenTree")
from company.models import Company, ManufacturerPart
from django.contrib.auth.models import User
from django.core.exceptions import ObjectDoesNotExist, PermissionDenied
from django.db.models.deletion import ProtectedError
from django.test import TestCase
from part.models import Part

from inventree_kicad_library_importer.history import (
    compare,
    digest,
    history,
    migration_report,
    value,
)
from inventree_kicad_library_importer.models import (
    AcceptedField,
    ImportProfile,
    ReviewEvent,
    SourceEntry,
    SourceLibrary,
)
from inventree_kicad_library_importer.repeat import decide, export, preview, relocation


def symbol(key="A", desc="One", mpn="ABC-01"):
    return f'(symbol "{key}" (property "Manufacturer" "Test Foundry")(property "MPN" "{mpn}")(property "Description" "{desc}")(property "Footprint" "Pkg:{key}"))'


class RepeatTests(TestCase):
    def setUp(self):
        self.u = User.objects.create(username="review-author", is_superuser=True)
        self.lib = SourceLibrary.objects.create(name="Lab")
        self.profile = ImportProfile.objects.create(
            name="Lab mapping",
            configuration=dict(
                manufacturer="Manufacturer",
                mpn="MPN",
                description="Description",
                mappings=[],
            ),
        )
        self.maker = Company.objects.create(name="Test Foundry", is_manufacturer=True)
        self.part = Part.objects.create(
            name="Lab target", description="Local", purchaseable=True
        )
        self.mp = ManufacturerPart.objects.create(
            manufacturer=self.maker, MPN="ABC-01", part=self.part
        )

    def plan(self, body=None, **opts):
        return preview(
            self.u,
            self.lib,
            self.profile,
            ("(kicad_symbol_lib " + (body or symbol()) + ")").encode(),
            opts,
        )

    def accept(self, p, choice="keep"):
        return decide(
            self.u,
            p.pk,
            self.part.pk,
            {"description": choice},
            "Verified drawing",
            True,
        )

    def test_states(self):
        a, b, c = map(value, ["A", "B", "C"])
        base = dict(source=a, target=a)
        for x, y, z in [
            (a, a, "Unchanged"),
            (b, a, "Source changed"),
            (a, b, "Catalogue changed"),
            (b, b, "Converged"),
            (b, c, "Conflict"),
        ]:
            self.assertEqual(compare(base, x, y), z)
        self.assertNotEqual(value(""), value(None))
        self.assertNotEqual(value("0"), value(""))
        self.assertEqual(compare(dict(source=a, target=b), a, b), "Unchanged")

    def test_legacy(self):
        for record in [
            dict(part_fields={"description": "One"}),
            dict(format=2, part_field_hashes={"description": digest("One")}),
        ]:
            base = history(record)["description"]
            self.assertEqual(
                compare(base, value("One"), value("Two")), "Catalogue changed"
            )
        self.assertEqual(
            migration_report([dict(source_id="Lab:A")], [])[0]["status"],
            "Missing source",
        )
        record = dict(
            library_id="Lab",
            source_id="Lab:A",
            manufacturer="Test Foundry",
            mpn="ABC-01",
            parameters={},
            part_fields={"description": "One"},
        )
        p = self.plan(legacy=[record])
        with self.assertRaises(ValueError):
            self.accept(p, "take")
        self.assertEqual(self.accept(p)["writes"], 0)
        self.assertFalse(self.plan(legacy=[record, record]).plan)

    def test_retry(self):
        a = self.plan()
        b = self.plan()
        self.assertEqual(self.accept(a, "take")["writes"], 1)
        self.assertEqual(self.accept(a, "take")["writes"], 0)
        with self.assertRaises(ValueError):
            self.accept(b)
        repeated = self.plan()
        self.assertEqual(
            repeated.plan[str(self.part.pk)]["fields"]["description"]["state"],
            "Unchanged",
        )
        self.assertEqual(self.accept(repeated)["writes"], 0)
        with self.assertRaises(ProtectedError):
            self.mp.delete()

    def test_concurrent_edit(self):
        p = self.plan()
        Part.objects.filter(pk=self.part.pk).update(description="Override")
        with self.assertRaises(ValueError):
            self.accept(p, "take")
        self.assertFalse(
            ReviewEvent.objects.filter(snapshot__library=self.lib).exists()
        )
        self.assertFalse(AcceptedField.objects.filter(library=self.lib).exists())

    def test_variants(self):
        self.assertFalse(self.plan(symbol() + symbol("B", "Two")).plan)
        self.accept(self.plan(symbol() + symbol("B")))
        self.assertEqual(SourceEntry.objects.filter(library=self.lib).count(), 2)
        self.assertFalse(self.plan().plan)
        self.assertEqual(AcceptedField.objects.filter(library=self.lib).count(), 1)
        self.assertEqual(
            {
                e.variant["footprint"]
                for e in SourceEntry.objects.filter(library=self.lib).all()
            },
            {"Pkg:A", "Pkg:B"},
        )

    def test_rename_and_order(self):
        self.accept(self.plan())
        first = SourceEntry.objects.filter(library=self.lib).get().pk
        self.assertFalse(self.plan(symbol("B")).plan)
        self.accept(self.plan(symbol("B"), renames={"B": "A"}))
        self.assertEqual(SourceEntry.objects.filter(library=self.lib).get().pk, first)
        self.assertFalse(self.plan(symbol() + symbol("B")).plan)
        self.assertEqual(self.plan().evidence["order"], "Older")
        self.accept(self.plan(symbol("B", "Second")))
        with self.assertRaises(ValueError):
            self.accept(self.plan(symbol("B")))

    def test_alias_and_relocation(self):
        self.assertFalse(self.plan(symbol(mpn="ABC")).plan)
        self.accept(
            self.plan(symbol(mpn="ABC"), aliases={"A": ["Test Foundry", "ABC-01"]})
        )
        self.assertFalse(self.plan().plan)
        self.lib.refresh_from_db()
        doc = export(self.lib)
        doc["entries"][0]["local_target"] = 9999
        self.assertEqual(relocation(doc), [["A", "Verified", self.part.pk]])
        doc["entries"][0]["primary"][1] = "bad"
        self.assertEqual(relocation(doc)[0][1], "Unresolved")
        self.lib = SourceLibrary.objects.create(name="Other")
        self.assertFalse(self.plan(symbol(mpn="ABC")).plan)

    def test_permission_and_stale_mapping(self):
        p = self.plan()
        other = User.objects.create(username="another", is_superuser=True)
        with self.assertRaises(ObjectDoesNotExist):
            decide(other, p.pk, self.part.pk, None, "Later", False)

        self.u.is_superuser = False
        with self.assertRaises(PermissionDenied):
            self.accept(p)
        self.u.is_superuser = True
        self.profile.revision += 1
        self.profile.save()
        with self.assertRaises(ValueError):
            self.accept(p)

    def test_partial_retry(self):
        second = Part.objects.create(
            name="Other target", description="Local", purchaseable=True
        )
        ManufacturerPart.objects.create(
            manufacturer=self.maker, MPN="ABC-02", part=second
        )
        p = self.plan(symbol() + symbol("B", mpn="ABC-02"))
        decide(self.u, p.pk, second.pk, None, "Check later", False)
        self.accept(p, "take")
        self.assertEqual(self.accept(p, "take")["writes"], 0)
        self.assertEqual(
            decide(self.u, p.pk, second.pk, {"description": "take"}, "OK", True)[
                "writes"
            ],
            1,
        )
        self.assertEqual(
            ReviewEvent.objects.filter(
                snapshot__library=self.lib, receipt__isnull=False
            ).count(),
            2,
        )

    def test_endpoint(self):
        url = "/plugin/kicad-library-importer/repeat/"
        self.assertIn(self.client.get(url).status_code, [401, 403])
        self.client.force_login(User.objects.create(username="none"))
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.u)
        self.assertEqual(self.client.get(url).status_code, 200)

    def test_same_key_distinct_libraries(self):
        self.accept(self.plan())
        self.lib = SourceLibrary.objects.create(name="Independent")
        other = Part.objects.create(
            name="Second part", description="Same name", purchaseable=True
        )
        ManufacturerPart.objects.create(
            part=other, manufacturer=self.maker, MPN="Different"
        )
        p = self.plan(symbol(mpn="Different"))
        decide(
            self.u, p.pk, other.pk, {"description": "keep"}, "Different library", True
        )
        self.assertEqual(SourceEntry.objects.filter(key="A").count(), 2)
        self.assertFalse(self.plan(symbol()).plan)

    def test_legacy_hash_drift_and_guards(self):
        r = dict(
            library_id="Lab",
            source_id="Lib:A",
            manufacturer="Test Foundry",
            mpn="ABC-01",
            format=2,
            part_field_hashes={"description": digest("One")},
            dirty_source=False,
        )
        p = self.plan(legacy=[r], legacy_namespace="Lib")
        field = p.plan[str(self.part.pk)]["fields"]["description"]
        self.assertEqual(field["state"], "Catalogue changed")
        self.assertEqual(field["previous"]["source"]["state"], "hash")
        self.assertFalse(
            self.plan(legacy=[dict(r, dirty_source=True)], legacy_namespace="Lib").plan
        )
        self.assertFalse(
            self.plan(
                legacy=[dict(r, manufacturer="Wrong")], legacy_namespace="Lib"
            ).plan
        )
        self.assertFalse(
            self.plan(
                legacy=[dict(r, source_id="Lib:missing")], legacy_namespace="Lib"
            ).plan
        )
        self.assertFalse(self.plan(legacy=[r]).plan)

    def test_profile_manager_without_link_permission(self):
        from django.contrib.auth.models import Permission

        user = User.objects.create(username="scoped")
        user.user_permissions.add(
            *Permission.objects.filter(
                codename__in=[
                    "view_part",
                    "view_partcategory",
                    "view_company",
                    "view_manufacturerpart",
                    "view_parameter",
                    "view_parametertemplate",
                    "change_part",
                    "manage_importprofile",
                    "view_sourcesnapshot",
                    "add_sourcesnapshot",
                    "add_reviewevent",
                ]
            )
        )
        user = User.objects.get(pk=user.pk)
        self.u = user
        p = self.plan()
        with self.assertRaises(PermissionDenied):
            self.accept(p)
        self.assertFalse(SourceEntry.objects.filter(library=self.lib).exists())

    def test_transaction_rollback_and_target_identity(self):
        from unittest.mock import patch

        p = self.plan()
        with patch.object(
            ReviewEvent.objects, "create", side_effect=RuntimeError("interrupted")
        ):
            with self.assertRaises(RuntimeError):
                self.accept(p, "take")
        self.part.refresh_from_db()
        self.assertEqual(self.part.description, "Local")
        self.assertFalse(SourceEntry.objects.filter(library=self.lib).exists())
        self.assertFalse(AcceptedField.objects.filter(library=self.lib).exists())
        self.accept(p, "take")
        self.mp.MPN = "ABC-01-R"
        self.mp.save()
        self.assertFalse(self.plan().plan)

    def test_protected_parameter_and_commit(self):
        from common.models import ParameterTemplate

        ParameterTemplate.objects.create(name="Internal qualification notes")
        self.profile.configuration["mappings"] = [
            ["Description", "Internal qualification notes"]
        ]
        self.profile.save()
        p = self.plan(commit="a" * 40)
        with self.assertRaises(ValueError):
            decide(
                self.u,
                p.pk,
                self.part.pk,
                {
                    "description": "take",
                    "parameter:Internal qualification notes": "take",
                },
                "No",
                True,
            )
        self.assertFalse(AcceptedField.objects.filter(library=self.lib).exists())
        with self.assertRaises(ValueError):
            self.plan(symbol(desc="Changed"), commit="a" * 40)

    def test_no_bypass_through_original_import(self):
        from part.models import PartCategory

        from inventree_kicad_library_importer.library_import import review_batch

        self.accept(self.plan())
        cat = PartCategory.objects.create(name="Original route")
        row = dict(
            name="A",
            manufacturer=self.maker.name,
            mpn=self.mp.MPN,
            category=cat.pk,
            parameters={},
            description="Override",
        )
        r = review_batch(self.u, [row], False)[0]
        if r.get("token"):
            result = review_batch(self.u, [r["token"]], True)[0]
            self.assertIn("Linked part", str(result))
        else:
            self.assertIn("Linked part", str(r))
        self.part.refresh_from_db()
        self.assertEqual(self.part.description, "Local")

    def test_catalogue_policy_survives_profile_changes(self):
        p = self.plan(catalogue_fields=["description"])
        with self.assertRaises(ValueError):
            self.accept(p, "take")
        self.accept(p)
        later = self.plan(symbol(desc="Next"))
        self.assertEqual(
            later.plan[str(self.part.pk)]["fields"]["description"]["owner"], "Catalogue"
        )
        with self.assertRaises(ValueError):
            self.accept(later, "take")

    def guided(self, dirty=False):
        import hashlib
        from functools import partial

        from inventree_kicad_library_importer.guided import LEGACY, review
        from inventree_kicad_library_importer.models import ImportProfileSet

        self.profile.configuration["rules"] = dict(
            enabled=True, mode="ANY", conditions=[["Symbol name", "Equals", "A"]]
        )
        self.profile.save()
        group = ImportProfileSet.objects.create(name="Technical")
        group.profiles.add(self.profile)
        raw = ("(kicad_symbol_lib " + symbol(desc="Local") + ")").encode()
        self.part.metadata = {
            LEGACY: dict(
                source_id="Lab:A",
                library_id="Lab",
                mpn="ABC-01",
                manufacturer="Test Foundry",
                dirty_source=dirty,
                source_sha256=hashlib.sha256(raw).hexdigest(),
                part_fields={"description": "Local"},
            )
        }
        self.part.save()
        return partial(review, self.u, group.pk, "Lab", "a" * 40, raw, self.profile.pk)

    def test_guided_read_only_and_replay(self):
        run = self.guided()
        row = run()["rows"]["A"]
        self.assertFalse(self.lib.sourcesnapshot_set.exists())
        self.assertEqual(row["status"], "Adopt history")
        batch = {"A": row["token"]}
        self.assertEqual(run(batch, "Verified", True)["writes"], 0)
        self.assertEqual(run()["rows"]["A"]["status"], "Already linked")
        with self.assertRaises(ValueError):
            run(batch, "Repeat", True)
        self.assertEqual(
            ReviewEvent.objects.filter(snapshot__library=self.lib).count(), 1
        )

    def test_guided_requires_new_baseline_consent(self):
        run = self.guided(True)
        row = run()["rows"]["A"]
        self.assertEqual(row["status"], "New baseline")
        batch = {"A": row["token"]}
        with self.assertRaises(ValueError):
            run(batch, "Verified", True)
        self.assertFalse(SourceEntry.objects.filter(library=self.lib).exists())
        self.assertEqual(run(batch, "Verified", True, True)["writes"], 0)
        self.part.refresh_from_db()
        self.assertEqual(self.part.description, "Local")

    def test_guided_stale_or_forged(self):
        from django.core.signing import BadSignature

        run = self.guided()
        token = run()["rows"]["A"]["token"]
        with self.assertRaises(BadSignature):
            run({"A": token + "x"}, "Verified", True)
        self.part.description = "Edited"
        self.part.save()
        self.assertEqual(run()["rows"]["A"]["status"], "Blocked")
        with self.assertRaises(ValueError):
            run({"A": token}, "Verified", True)
        self.assertFalse(SourceEntry.objects.filter(library=self.lib).exists())

    def test_guided_permission(self):
        run = self.guided()
        self.u.is_active = False
        with self.assertRaises(PermissionDenied):
            run()

    def test_guided_preserves_catalogue_fields(self):
        from inventree_kicad_library_importer.guided import verify

        rec = dict(
            manufacturer="M",
            mpn="1",
            parameters={"Ordering Code Conditions": "Standard"},
            part_fields={"description": "One"},
        )
        protected = dict(
            owner="Catalogue", incoming=value("Standard"), current=value("Standard")
        )
        plan = dict(
            target=1,
            links=[dict(entry=None, source=dict(identity=["M", "1"]))],
            fields={
                "description": dict(
                    owner="Shared review", incoming=value("One"), current=value("One")
                ),
                "parameter:Ordering Code Conditions": protected,
            },
        )
        verify(plan, rec, 1)
        protected["current"] = value("Revised")
        with self.assertRaises(ValueError):
            verify(plan, rec, 1)
