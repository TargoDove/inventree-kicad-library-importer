"""Reviewed repeat imports. Database state is authoritative for all writes."""

import hashlib
import json
from collections import defaultdict
from datetime import timedelta

from common.models import Parameter
from company.models import Company, ManufacturerPart
from django.contrib.contenttypes.models import ContentType
from django.core.exceptions import (
    MultipleObjectsReturned,
    ObjectDoesNotExist,
    PermissionDenied,
    ValidationError,
)
from django.db import IntegrityError, OperationalError, transaction
from django.db.models import F
from django.shortcuts import render
from django.utils import timezone
from part.models import Part
from rest_framework.response import Response

from .history import compare, digest, migration_report, value
from .library_import import VIEW_MODELS, LibraryImport, require, templates
from .models import (
    AcceptedField,
    CatalogueLink,
    HistoricalKey,
    ImportProfile,
    ReviewEvent,
    SourceEntry,
    SourceLibrary,
    SourceSnapshot,
)
from .profiles import MANAGE
from .symbols import scan


def permit(user, action):
    if not user.has_perm("inventree_kicad_library_importer." + action):
        raise PermissionDenied("Missing " + action + " permission")


def access(user, write=False):
    permit(user, "view_sourcesnapshot")
    if not user.is_active or not user.has_perm(MANAGE):
        raise PermissionDenied
    for model in VIEW_MODELS:
        require(user, model, "view")
    if write:
        require(user, Part, "change")


def check(condition, message):
    if not condition:
        raise ValueError(message)


def rows_of(manager, lock):
    return manager.select_for_update() if lock else manager.all()


def resolve(identity, lock=False):
    maker, mpn = identity
    check(
        all(isinstance(x, str) and x and x == x.strip() for x in identity),
        "Missing or padded identity",
    )
    company = rows_of(Company.objects, lock).get(name=maker, is_manufacturer=True)
    return rows_of(ManufacturerPart.objects, lock).get(manufacturer=company, MPN=mpn)


def source_view(entry):
    return dict(id=str(entry.pk), key=entry.key, variant=entry.variant)


def mapping(profile):
    c = profile.configuration
    result = {"description": c.get("description")}
    for src, target in c["mappings"]:
        check(
            src not in ("Footprint", "Datasheet", "Supplier Part Number", "3D Model")
            and target not in ("Footprint", "KiCad Footprint"),
            "Remove variant and sourcing mappings from this profile",
        )
        result["parameter:" + target] = src
    return result


def plan_target(lib, items, profile, lock=False):
    links = []
    for item in items:
        e = (
            rows_of(SourceEntry.objects, lock)
            .filter(library=lib, key=item["previous"])
            .first()
        )
        if e:
            link = rows_of(CatalogueLink.objects, lock).get(entry=e)
            check(link.identity == item["identity"], "Source identity changed")
            check(
                link.alias.get("target", link.identity) == item["primary"],
                "Primary or alias changed",
            )
        else:
            check(item["previous"] == item["key"], "Unknown rename source")
        if not e or item["previous"] != item["key"]:
            check(
                not HistoricalKey.objects.filter(library=lib, key=item["key"]).exists(),
                "Reserved historical key",
            )
        primary = resolve(item["primary"], lock)
        if e:
            check(
                link.primary_id == primary.pk and link.part_id == primary.part_id,
                "Catalogue identity changed",
            )
        if item["identity"] != item["primary"]:
            check(
                not ManufacturerPart.objects.filter(
                    manufacturer__name=item["identity"][0], MPN=item["identity"][1]
                )
                .exclude(part_id=primary.part_id)
                .exists(),
                "Alias points to another part",
            )
        links.append(
            dict(
                entry=source_view(e) if e else None,
                primary=primary.pk,
                target=primary.part_id,
                source=item,
            )
        )
    check(
        len({i["primary"] for i in links}) == 1,
        "Different primary commercial identities",
    )
    part = rows_of(Part.objects, lock).get(
        pk=links[0]["target"], active=True, locked=False
    )
    existing = CatalogueLink.objects.filter(part=part)
    check(not existing.exclude(primary=primary).exists(), "Different existing primary")
    check(
        not existing.exclude(entry__library=lib).exists(),
        "Another library owns this target",
    )
    check(
        set(existing.values_list("entry__key", flat=True))
        <= {i["previous"] for i in items},
        "Include all linked variants or review the missing symbol",
    )
    fields = {}
    for field, src in mapping(profile).items():
        if not src:
            continue
        sources = [value(i["fields"].get(src)) for i in items]
        check(all(v == sources[0] for v in sources), "Variants disagree on " + field)
        param = None
        template = None
        if field == "description":
            current = part.description
        else:
            template = rows_of(templates(), lock).get(name=field.split(":", 1)[1])
            params = rows_of(Parameter.objects, lock).filter(
                model_type=ContentType.objects.get_for_model(Part),
                model_id=part.pk,
                template=template,
            )
            param = params.get() if params.exists() else None
            current = param.data if param else None
        live = value(current)
        accepted = (
            rows_of(AcceptedField.objects, lock).filter(part=part, field=field).first()
        )
        if accepted:
            check(accepted.library_id == lib.pk, "Conflicting field owner")
        base = accepted.baseline if accepted else None
        legacy = [i["legacy"][field] for i in items if field in i.get("legacy", {})]
        if legacy:
            check(
                not accepted and all(b == legacy[0] for b in legacy),
                "Conflicting legacy baseline",
            )
            base = legacy[0]
        owner = "Shared review" if field == "description" else "CAD technical"
        if field.startswith("parameter:") and any(
            k in (field + " " + src).lower()
            for k in (
                "stock",
                "supplier",
                "price",
                "order",
                "approval",
                "cost",
                "internal",
                "footprint",
                "mpn",
                "manufacturer",
                "qualification",
                "note",
                "source id",
                "relationship",
            )
        ):
            owner = "Catalogue"
        state = compare(base, sources[0], live)
        if field in items[0].get("protected", []) or (
            accepted and base.get("owner") == "Catalogue"
        ):
            owner = "Catalogue"
        if accepted and (
            base.get("mapping") != src
            or base.get("template") != (template.pk if template else None)
        ):
            state = "Mapping changed"
        fields[field] = dict(
            previous=base,
            current=live,
            incoming=sources[0],
            state=state,
            owner=owner,
            mapping=src,
            template=template.pk if template else None,
            parameter=param.pk if param else None,
        )
    check(fields, "Choose at least one mapped field")
    return dict(
        target=part.pk,
        part_name=part.name,
        links=links,
        fields=fields,
        profile=profile.pk,
        revision=profile.revision,
        config=digest(profile.configuration),
        version=digest([f.value_to_string(part) for f in part._meta.concrete_fields]),
    )


PROBLEMS = (
    ValueError,
    TypeError,
    KeyError,
    AttributeError,
    IndexError,
    ObjectDoesNotExist,
    MultipleObjectsReturned,
    ValidationError,
)


@transaction.atomic
def preview(user, lib, profile, raw, options):
    access(user)
    permit(user, "add_sourcesnapshot")
    lib.refresh_from_db()
    profile.refresh_from_db()
    check(0 < len(raw) <= 16 * 1024 * 1024, "Invalid file size")
    rows = scan(raw.decode("utf-8-sig"))
    names = {r["name"] for r in rows}
    check(len(names) == len(rows), "Duplicate source key")
    sha = hashlib.sha256(raw).hexdigest()
    older = (
        sha != lib.head
        and SourceSnapshot.objects.filter(
            library=lib, digest=sha, started=True
        ).exists()
    )
    commit = options.get("commit", "")
    check(
        not commit
        or (len(commit) in (40, 64) and all(c in "0123456789abcdef" for c in commit)),
        "Expected full Git hash",
    )
    check(
        not commit
        or not SourceSnapshot.objects.filter(library=lib, evidence__commit=commit)
        .exclude(digest=sha)
        .exists(),
        "Commit has different content",
    )
    renames = options.get("renames", {})
    aliases = options.get("aliases", {})
    check(
        set(renames) <= names
        and not set(renames.values()) & names
        and len(set(renames.values())) == len(renames),
        "Ambiguous rename",
    )
    check(set(aliases) <= names, "Unknown alias source")
    selected = options.get("keys", list(names))
    check(
        isinstance(selected, list) and len(selected) == len(set(selected)) and selected,
        "Choose distinct keys",
    )
    check(
        set(renames) <= set(selected) and set(aliases) <= set(selected),
        "Select renamed and aliased keys",
    )
    namespace = options.get("legacy_namespace", lib.name)
    check(isinstance(namespace, str) and namespace.strip(), "Invalid legacy namespace")
    check(
        set(selected) <= names and len(selected) <= 100, "Select up to 100 source keys"
    )
    check(
        not (
            set(options)
            - {
                "legacy",
                "legacy_namespace",
                "renames",
                "aliases",
                "keys",
                "commit",
                "catalogue_fields",
            }
        ),
        "Unsupported review option",
    )
    protected = options.get("catalogue_fields", [])
    check(
        isinstance(protected, list) and set(protected) <= set(mapping(profile)),
        "Unknown catalogue field",
    )
    if "legacy" in options:
        check(
            isinstance(options["legacy"], list) and options["legacy"],
            "No legacy records",
        )
    check(len(options.get("legacy", [])) <= 2000, "Too many ownership records")
    report = migration_report(options.get("legacy", []), rows)
    legacy = {r["key"]: r for r in report}
    groups = defaultdict(list)
    issues = []
    config = profile.configuration
    existing = set(
        SourceEntry.objects.filter(library=lib).values_list("key", flat=True)
    )
    blocked = set()
    for row in rows:
        key = row["name"]
        if key not in selected or (report and key not in legacy):
            continue
        previous = renames.get(key, key)
        try:
            check(
                not row["error"] and 0 < len(key) <= 255, row["error"] or "Invalid key"
            )
            f = row["fields"]
            identity = [f[config["manufacturer"]], f[config["mpn"]]]
            check(
                all(x and x.strip() == x for x in identity),
                "Missing or padded identity",
            )
            entry = SourceEntry.objects.filter(library=lib, key=previous).first()
            primary = aliases.get(
                key,
                entry.cataloguelink.alias.get("target", identity)
                if entry
                else identity,
            )
            check(
                isinstance(primary, list) and len(primary) == 2,
                "Alias must specify manufacturer and full MPN",
            )
            mp = resolve(primary)
            fields = {k: f[k] for k in mapping(profile).values() if k and k in f}
            item = dict(
                key=key,
                previous=previous,
                protected=protected,
                identity=identity,
                primary=primary,
                fields=fields,
                variant=dict(
                    footprint=f.get("Footprint"),
                    bases=row.get("bases", []),
                    inherited=row.get("inherited", []),
                    in_bom=row.get("in_bom"),
                    unmapped=sorted(
                        set(f) - set(fields) - {config["manufacturer"], config["mpn"]}
                    ),
                    digest=digest(f),
                ),
            )
            if key in legacy:
                record = legacy[key]["record"]
                check(
                    not record.get("dirty_source"),
                    "Dirty legacy source requires reconciliation",
                )
                check(
                    legacy[key]["status"] == "Review"
                    and not entry
                    and len(report) == len(legacy),
                    "Ambiguous legacy owner",
                )
                check(
                    record.get("library_id") == lib.name
                    and [record.get("manufacturer"), record.get("mpn")] == identity,
                    "Legacy identity mismatch",
                )
                check(
                    record.get("source_id") in (key, namespace + ":" + key),
                    "Legacy scope mismatch",
                )
                item["legacy"] = legacy[key]["fields"]
                item["adopt"] = True
            groups[mp.part_id].append(item)
        except PROBLEMS as exc:
            issues.append([key, str(exc) or "Unresolved identity"])
            if previous in existing:
                blocked.add(
                    SourceEntry.objects.get(
                        library=lib, key=previous
                    ).cataloguelink.part_id
                )
    plans = {}
    for pk, items in groups.items():
        try:
            check(pk not in blocked, "Variant has identity conflict")
            plans[str(pk)] = plan_target(lib, items, profile)
        except PROBLEMS as exc:
            issues.append([", ".join(i["key"] for i in items), str(exc)])
    evidence = dict(
        schema=1,
        unmapped=[k for k, v in mapping(profile).items() if not v],
        parser="0.3.0",
        commit=commit,
        order="Older" if older else "Same" if sha == lib.head else "Unknown",
        issues=issues,
        missing=sorted(existing - names - set(renames.values())),
        legacy=report,
        namespace=namespace,
        source_count=len(rows),
        profile=profile.pk,
    )
    return SourceSnapshot.objects.create(
        library=lib,
        reviewer=user,
        digest=sha,
        parent=lib.head,
        generation=lib.generation,
        evidence=evidence,
        plan=plans,
    )


def present(snap):
    return dict(
        id=str(snap.pk),
        library=str(snap.library_id),
        digest=snap.digest,
        parent=snap.parent,
        evidence=snap.evidence,
        plan=snap.plan,
        events=list(
            snap.reviewevent_set.order_by("pk").values(
                "target", "receipt", "created", "resolution"
            )
        ),
    )


@transaction.atomic
def decide(user, sid, target, choices, reason, confirmed):
    access(user, True)
    snap = SourceSnapshot.objects.select_for_update().get(pk=sid, reviewer=user)
    plan = snap.plan[str(target)]
    permit(user, "add_reviewevent")
    if any(not item["entry"] for item in plan["links"]):
        permit(user, "add_cataloguelink")
    if any(
        item["source"]["previous"] != item["source"]["key"] for item in plan["links"]
    ):
        permit(user, "change_sourceentry")
    if any(item["source"].get("adopt") for item in plan["links"]):
        permit(user, "add_acceptedfield")
    receipt = f"{snap.pk}:{target}"
    done = ReviewEvent.objects.filter(receipt=receipt).first()
    if done:
        return dict(status="Already committed", writes=0)
    check(reason.strip() and len(reason) <= 500, "Give a reason")
    check(snap.created > timezone.now() - timedelta(hours=24), "Expired review")
    if choices is None:
        ReviewEvent.objects.create(
            snapshot=snap,
            target=target,
            resolution=dict(status="Deferred", reason=reason),
        )
        return dict(status="Deferred", writes=0)
    check(
        confirmed is True and snap.evidence["order"] != "Older",
        "Confirm revision and identities. Older content is read-only",
    )
    lib = SourceLibrary.objects.select_for_update().get(pk=snap.library_id)
    check(
        lib.generation == snap.generation + int(snap.started),
        "Stale library. Preview again",
    )
    if not snap.started:
        check(
            SourceLibrary.objects.filter(
                pk=lib.pk, generation=snap.generation, head=snap.parent
            ).update(head=snap.digest, generation=F("generation") + 1)
            == 1,
            "Concurrent review",
        )
        snap.started = True
        snap.save(update_fields=["started"])
    profile = ImportProfile.objects.select_for_update().get(pk=plan["profile"])
    items = [i["source"] for i in plan["links"]]
    check(
        plan_target(lib, items, profile, True) == plan,
        "Stale target or mapping. Preview again",
    )
    part = Part.objects.select_for_update().get(pk=target)
    for link in plan["links"]:
        item = link["source"]
        if link["entry"]:
            entry = SourceEntry.objects.get(pk=link["entry"]["id"])
            entry.key = item["key"]
            entry.variant = item["variant"]
            entry.save()
        else:
            entry = SourceEntry.objects.create(
                library=lib, key=item["key"], variant=item["variant"]
            )
            alias = (
                {}
                if item["identity"] == item["primary"]
                else dict(
                    target=item["primary"],
                    reason=reason,
                    reviewer=user.pk,
                    scope="catalogue only",
                )
            )
            CatalogueLink.objects.create(
                entry=entry,
                part=part,
                primary_id=link["primary"],
                identity=item["identity"],
                alias=alias,
            )
        HistoricalKey.objects.get_or_create(library=lib, entry=entry, key=entry.key)
    writes = 0
    check(set(choices) == set(plan["fields"]), "Decide every field")
    for field, detail in plan["fields"].items():
        incoming = detail["incoming"]
        live = detail["current"]
        choice = choices[field]
        check(choice in ("keep", "take"), "Invalid resolution")
        if choice == "take":
            check(
                not any(i.get("adopt") for i in items),
                "Adoption cannot write catalogue values",
            )
            check(
                detail["owner"] != "Catalogue"
                and detail["state"] not in ("Unchanged", "Converged")
                and incoming["state"] == "value",
                "Protected, unchanged or empty field",
            )
            if incoming != live:
                text = incoming["text"]
                if field == "description":
                    part.description = text
                    part.full_clean()
                    part.save(update_fields=["description"])
                    part.refresh_from_db()
                    check(part.description == text, "Description converted")
                else:
                    if not Part.check_related_permission(
                        "change" if detail["parameter"] else "add", user
                    ):
                        raise PermissionDenied
                    p = (
                        Parameter.objects.get(pk=detail["parameter"])
                        if detail["parameter"]
                        else Parameter(
                            model_type=ContentType.objects.get_for_model(Part),
                            model_id=part.pk,
                            template_id=detail["template"],
                        )
                    )
                    p.data = text
                    p.full_clean()
                    p.save(updated_by=user)
                    p.refresh_from_db()
                    check(p.data == text, "Unexpected conversion")
                live = incoming
                writes += 1
        AcceptedField.objects.update_or_create(
            part=part,
            library=lib,
            field=field,
            defaults=dict(
                baseline=dict(
                    source=incoming,
                    target=live,
                    owner=detail["owner"],
                    mapping=detail["mapping"],
                    template=detail["template"],
                    schema=1,
                )
            ),
        )
    result = dict(status="Committed", writes=writes, choices=choices, reason=reason)
    ReviewEvent.objects.create(
        snapshot=snap, target=target, receipt=receipt, resolution=result
    )
    return result


def export(lib):
    entries = []
    for entry in lib.sourceentry_set.all():
        link = entry.cataloguelink
        entries.append(
            dict(
                **source_view(entry),
                identity=link.identity,
                primary=link.alias.get("target", link.identity),
                alias=link.alias,
                keys=list(entry.historicalkey_set.values_list("key", flat=True)),
                local_target=link.part_id,
                fields={
                    v.field: v.baseline
                    for v in AcceptedField.objects.filter(part=link.part, library=lib)
                },
            )
        )
    return dict(
        schema=1,
        library=str(lib.pk),
        name=lib.name,
        head=lib.head,
        entries=entries,
        history=[
            dict(**present(s), created=s.created, reviewer=s.reviewer_id)
            for s in lib.sourcesnapshot_set.order_by("created")
        ],
    )


def relocation(manifest):
    check(
        manifest["schema"] == 1 and len(manifest["entries"]) <= 2000, "Invalid manifest"
    )
    result = []
    keys = [item["key"] for item in manifest["entries"]]
    check(len(keys) == len(set(keys)), "Repeated key in manifest")
    for item in manifest["entries"]:
        try:
            mp = resolve(item["primary"])
            part = Part.objects.get(pk=mp.part_id, active=True, locked=False)
            entry = SourceEntry.objects.filter(
                library_id=manifest["library"], key=item["key"]
            ).first()
            status = "Review destination"
            if not entry and (
                HistoricalKey.objects.filter(
                    library_id=manifest["library"], key=item["key"]
                ).exists()
                or CatalogueLink.objects.filter(part=part)
                .exclude(entry__library_id=manifest["library"])
                .exists()
            ):
                status = "Conflict"
            if entry:
                status = (
                    "Verified"
                    if (
                        str(entry.pk) == item["id"]
                        and entry.cataloguelink.primary_id == mp.pk
                        and entry.cataloguelink.identity == item["identity"]
                        and entry.cataloguelink.alias.get(
                            "target", entry.cataloguelink.identity
                        )
                        == item["primary"]
                        and entry.cataloguelink.part_id == part.pk
                    )
                    else "Conflict"
                )
            result.append([item["key"], status, part.pk])
        except PROBLEMS:
            result.append([item["key"], "Unresolved", None])
    return result


class RepeatImport(LibraryImport):
    def get(self, request):
        access(request.user)
        return render(request, "inventree_kicad_library_importer/repeat.html")

    def post(self, request):
        user = request.user
        access(user)
        data = request.data
        try:
            action = data.get("action")
            if action == "register":
                access(user, True)
                permit(user, "add_sourcelibrary")
                name = data["name"].strip()
                check(0 < len(name) <= 120, "Choose a library name")
                return Response({"id": str(SourceLibrary.objects.create(name=name).pk)})
            if action == "list":
                return Response(
                    dict(
                        libraries=list(
                            SourceLibrary.objects.values("id", "name", "head")
                        ),
                        profiles=list(ImportProfile.objects.values("id", "name")),
                        reviews=list(
                            SourceSnapshot.objects.filter(reviewer=user)
                            .order_by("-created")
                            .values("id", "library", "created", "digest")[:100]
                        ),
                    )
                )
            if action == "check":
                return Response(relocation(data["manifest"]))
            if action == "export":
                return Response(export(SourceLibrary.objects.get(pk=data["library"])))
            if action == "resume":
                return Response(
                    present(SourceSnapshot.objects.get(pk=data["id"], reviewer=user))
                )
            if action == "preview":
                upload = request.FILES["file"]
                check(
                    upload.size <= 16 * 1024 * 1024
                    and len(data.get("options", "")) <= 2000000,
                    "Upload too large",
                )
                options = json.loads(data.get("options", "{}"))
                for rec in options.get("legacy", []):
                    check(
                        set(rec)
                        <= {
                            "source_id",
                            "library_id",
                            "manufacturer",
                            "mpn",
                            "commit",
                            "source_sha256",
                            "dirty_source",
                            "format",
                            "parameters",
                            "part_fields",
                            "part_field_hashes",
                            "parameter_hashes",
                        },
                        "Supply only legacy ownership fields",
                    )
                return Response(
                    present(
                        preview(
                            user,
                            SourceLibrary.objects.get(pk=data["library"]),
                            ImportProfile.objects.get(pk=data["profile"]),
                            upload.read(),
                            options,
                        )
                    )
                )
            if action == "resolve":
                results = {}
                check(0 < len(data["decisions"]) <= 100, "Select targets")
                for pk, decision in data["decisions"].items():
                    try:
                        results[pk] = decide(
                            user,
                            data["id"],
                            int(pk),
                            decision.get("choices"),
                            decision["reason"],
                            decision.get("confirmed"),
                        )
                    except PROBLEMS as error:
                        results[pk] = {"status": "Rejected", "detail": str(error)}
                    except (OperationalError, IntegrityError):
                        results[pk] = {"status": "Retry after refreshing"}
                return Response(results)
            raise ValueError("Unknown action")
        except PROBLEMS as error:
            return Response({"detail": str(error)}, status=400)
        except (OperationalError, IntegrityError):
            return Response(
                {"detail": "Concurrent change or duplicate. Reload."}, status=409
            )
