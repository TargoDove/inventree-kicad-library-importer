"""Exact, versioned text comparisons. No case, whitespace or unit conversions."""

import json
import re
from hashlib import sha256


def digest(value):
    return sha256(
        json.dumps(
            value, sort_keys=True, ensure_ascii=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def value(text):
    if text is None:
        return {"state": "missing"}
    if not isinstance(text, str):
        raise ValueError("Expected text")
    return {"state": "blank" if not text.strip() else "value", "text": text}


def changed(old, new):
    if old.get("state") == "hash":
        return new["state"] == "missing" or digest(new["text"]) != old["sha256"]
    return old != new


def compare(base, source, target):
    if not base:
        return "Initial review"
    a = changed(base["source"], source)
    b = changed(base["target"], target)
    if a and b:
        return "Converged" if source == target else "Conflict"
    return "Source changed" if a else "Catalogue changed" if b else "Unchanged"


def history(record):
    if not isinstance(record, dict) or record.get("format", 1) not in (1, 2):
        raise ValueError("Unknown legacy format")
    result = {}
    hashed = record.get("format") == 2
    for key, prefix in [("part_field", ""), ("parameter", "parameter:")]:
        fields = record.get(key + ("_hashes" if hashed else "s"), {})
        if not isinstance(fields, dict):
            raise ValueError("Invalid legacy fields")
        for field, text in fields.items():
            if hashed:
                if not isinstance(text, str) or not re.fullmatch("[a-f0-9]{64}", text):
                    raise ValueError("Invalid legacy digest")
                old = {"state": "hash", "sha256": text}
            else:
                old = value(text)
            result[prefix + field] = {"source": old, "target": old}
    return result


def migration_report(records, rows):
    """Review only. Never interpret attachments, relationships or supplier approvals as authority."""
    index = {r["name"]: r for r in rows}
    report = []
    for record in records:
        fields = history(record)
        sid = record.get("source_id", "")
        key = sid.partition(":")[2] or sid
        row = index.get(key)
        status = "Review" if row else "Missing source"
        if sum(x.get("source_id") == sid for x in records) > 1:
            status = "Conflicting owners"
        report.append(dict(key=key, status=status, fields=fields, record=record))
    return report
