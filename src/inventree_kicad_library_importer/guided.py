"""Opt-in adoption of legacy ownership. Never change a catalogue value."""

import hashlib
import json
import re
from collections import defaultdict

from django.core import signing
from django.db import IntegrityError, transaction
from django.shortcuts import render
from part.models import Part
from rest_framework.response import Response

from .history import compare, digest, history
from .models import (
    AcceptedField,
    CatalogueLink,
    ImportProfileSet,
    SourceEntry,
    SourceLibrary,
)
from .repeat import PROBLEMS, LibraryImport, access, check, decide, permit, preview
from .symbols import scan

SALT = "ikli.guided.v1"
LEGACY = "energitrack_importer_v1"


def scope(group, name):
    index = defaultdict(list)
    for profile in group.profiles.select_for_update().all():
        rules = profile.configuration.get("rules", {})
        check(
            rules.get("enabled")
            and rules.get("mode") == "ANY"
            and rules.get("conditions")
            and not rules.get("exclusions")
            and not rules.get("groups"),
            "Choose a technical set with enabled ANY exact-name rules only",
        )
        for field, op, key in rules["conditions"]:
            check(
                field == "Symbol name" and op == "Equals" and key,
                "Use exact symbol names only",
            )
            index[key].append(profile)
    owners = defaultdict(list)
    for pk, meta in Part.objects.filter(metadata__has_key=LEGACY).values_list(
        "pk", "metadata"
    ):
        rec = meta[LEGACY]
        if isinstance(rec, dict) and rec.get("library_id") == name:
            owners[str(rec.get("source_id", "")).partition(":")[2]].append((pk, rec))
    return index, owners


def eligible(rec, name, key, sha):
    check(rec.get("source_id") == name + ":" + key, "Legacy namespace mismatch")
    check(type(rec.get("dirty_source")) is bool, "Unknown checkout state")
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
        "Unexpected legacy fields",
    )
    history(rec)
    if rec["dirty_source"]:
        return "New baseline"
    check(rec.get("source_sha256") == sha, "Recorded file hash differs")
    return "Adopt history"


def verify(plan, rec, pk):
    check(len(plan["links"]) == 1 and plan["target"] == pk, "Ambiguous target")
    link = plan["links"][0]
    check(
        link["entry"] is None
        and link["source"]["identity"] == [rec.get("manufacturer"), rec.get("mpn")],
        "Commercial identity differs",
    )
    saved = history(rec)
    check(
        any(f["owner"] != "Catalogue" for f in plan["fields"].values()),
        "Select technical fields",
    )
    for field, f in plan["fields"].items():
        check(f["incoming"] == f["current"], "Live difference in " + field)
        check(
            compare(saved.get(field), f["incoming"], f["current"]) == "Unchanged"
            or (field not in saved and f["current"]["state"] == "missing"),
            "Check legacy history for " + field,
        )


@transaction.atomic
def review(
    user,
    group_id,
    name,
    commit,
    raw,
    profile_id=None,
    selection=None,
    reason="",
    confirmed=False,
    fresh=False,
):
    apply = selection is not None
    access(user, apply)
    check(
        0 < len(name) <= 120 and ":" not in name and name == name.strip(),
        "Enter the original library name",
    )
    check(
        re.fullmatch(r"(?:[0-9a-f]{40}|[0-9a-f]{64})", commit),
        "Enter the full clean Git commit",
    )
    check(0 < len(raw) <= 16 * 1024 * 1024, "Check file size")
    sha = hashlib.sha256(raw).hexdigest()
    symbols = scan(raw.decode("utf-8-sig"))
    names = {r["name"] for r in symbols}
    check(len(names) == len(symbols), "Duplicate symbol")
    group = ImportProfileSet.objects.select_for_update().get(pk=group_id)
    index, owners = scope(group, name)
    check(index and owners, "No matching legacy ownership or exact mappings")
    if apply:
        for p in [
            "add_cataloguelink",
            "add_acceptedfield",
            "add_reviewevent",
            "add_sourcesnapshot",
        ]:
            permit(user, p)
        check(
            profile_id
            and confirmed is True
            and reason.strip()
            and len(reason) <= 500
            and isinstance(selection, dict)
            and 0 < len(selection) <= 100,
            "Confirm the clean source, selection and reason",
        )
    if not profile_id:
        return dict(
            sha=sha,
            profiles=sorted({p[0].pk for p in index.values()}),
            outside=sorted(owners.keys() - index.keys()),
            unowned=sorted(names - owners.keys() - index.keys()),
        )
    keys = sorted(k for k, p in index.items() if p[0].pk == profile_id)
    check(0 < len(keys) <= 100, "Choose a profile with 1–100 exact names")
    profile = index[keys[0]][0]
    if apply:
        check(selection.keys() <= set(keys), "Selection outside profile")
        keys = list(selection)
        list(
            Part.objects.select_for_update()
            .filter(pk__in=[pk for k in keys for pk, _ in owners[k]])
            .order_by("pk")
        )
        index, owners = scope(group, name)
    lib = SourceLibrary.objects.select_for_update().filter(name=name).first()
    if not lib:
        if apply:
            permit(user, "add_sourcelibrary")
        lib = SourceLibrary.objects.create(name=name)
    check(not lib.head or lib.head == sha, "Library has different accepted content")
    result = {}
    batches = defaultdict(list)
    for k in keys:
        try:
            check(len(index[k]) == 1, "Overlapping rules")
            check(len(owners[k]) == 1, "Missing or ambiguous owner")
            pk, rec = owners[k][0]
            check(k in names, "Source missing")
            if SourceEntry.objects.filter(
                library=lib, key=k, cataloguelink__part_id=pk
            ).exists():
                result[k] = dict(status="Already linked", part=pk)
                continue
            check(
                not CatalogueLink.objects.filter(part_id=pk).exists()
                and not AcceptedField.objects.filter(part_id=pk).exists(),
                "Already owned",
            )
            batches[eligible(rec, name, k, sha)].append(k)
        except PROBLEMS as exc:
            result[k] = dict(status="Blocked", detail=str(exc))
    prepared = []
    for mode, subset in batches.items():
        opts = dict(keys=subset, commit=commit)
        if mode == "Adopt history":
            opts["legacy"] = [owners[k][0][1] for k in subset]
        snap = preview(user, lib, profile, raw, opts)
        check(snap.evidence["order"] != "Older", "Older source")
        issues = dict(snap.evidence["issues"])
        for k in subset:
            pk, rec = owners[k][0]
            try:
                plan = snap.plan.get(str(pk))
                check(
                    plan and plan["links"][0]["source"]["key"] == k,
                    issues.get(k, "Check commercial identity and owner"),
                )
                verify(plan, rec, pk)
                evidence = digest(
                    [
                        user.pk,
                        name,
                        group.pk,
                        group.revision,
                        commit,
                        sha,
                        mode,
                        k,
                        rec,
                        plan,
                    ]
                )
                if apply:
                    check(
                        signing.loads(selection[k], salt=SALT, max_age=3600)
                        == evidence,
                        "Stale review",
                    )
                    check(
                        mode != "New baseline" or fresh is True,
                        "Confirm replacement baseline",
                    )
                result[k] = dict(
                    status=mode,
                    part=pk,
                    title=plan["part_name"],
                    identity=plan["links"][0]["source"]["identity"],
                    fields={
                        f: dict(v["current"], owner=v["owner"])
                        for f, v in plan["fields"].items()
                    },
                    token=signing.dumps(evidence, salt=SALT),
                )
            except PROBLEMS as exc:
                result[k] = dict(status="Blocked", detail=str(exc))
        prepared.append((snap, mode, subset))
    if not apply:
        transaction.set_rollback(True)
        return dict(profile=profile.name, rows=result, sha=sha)
    check(
        all("token" in row for row in result.values()) and len(prepared) == 1,
        "Review a single eligible route again",
    )
    snap, mode, subset = prepared[0]
    check(
        len(snap.plan) == len(keys) and not snap.evidence["issues"], "Incomplete review"
    )
    snap.evidence["guided"] = dict(
        route=mode,
        clean_attested=True,
        group=group.pk,
        owners={k: digest(owners[k][0][1]) for k in subset},
    )
    snap.save(update_fields=["evidence"])
    for pk, plan in snap.plan.items():
        receipt = decide(
            user, snap.pk, int(pk), dict.fromkeys(plan["fields"], "keep"), reason, True
        )
        check(
            receipt["writes"] == 0 and receipt["status"] == "Committed",
            "Unexpected receipt",
        )
    return dict(receipt=str(snap.pk), parts=len(keys), writes=0)


class GuidedImport(LibraryImport):
    def get(self, request):
        access(request.user)
        return render(
            request,
            "inventree_kicad_library_importer/guided.html",
            {"sets": ImportProfileSet.objects.all()},
        )

    def post(self, request):
        access(request.user)
        try:
            data = request.data
            upload = request.FILES["file"]
            check(upload.size <= 16 * 1024 * 1024, "File exceeds 16 MiB")
            action = data["action"]
            check(action in ("scan", "review", "apply"), "Unknown step")
            return Response(
                review(
                    request.user,
                    int(data["group"]),
                    data["library"],
                    data["commit"],
                    upload.read(),
                    None if action == "scan" else int(data["profile"]),
                    json.loads(data["selection"]) if action == "apply" else None,
                    data.get("reason", ""),
                    data.get("confirmed") == "yes",
                    data.get("fresh") == "yes",
                )
            )
        except (signing.BadSignature, IntegrityError):
            return Response(
                {"error": "Expired or conflicting selection. Review again."}, status=409
            )
        except PROBLEMS as exc:
            return Response({"error": str(exc) or "Invalid review"}, status=400)
