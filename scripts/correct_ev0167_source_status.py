import json
import shutil
from pathlib import Path
from datetime import datetime, timezone

path = Path("evaluation/scientific_evidence_review.json")
backup_path = Path("evaluation/scientific_evidence_review_before_EV0167_correction.json")
audit_path = Path("evaluation/ev0167_source_status_correction_audit.json")

with path.open("r", encoding="utf-8") as f:
    data = json.load(f)

records = data if isinstance(data, list) else next(
    (v for v in data.values() if isinstance(v, list)),
    None
)

if records is None:
    raise ValueError("Could not locate evidence records.")

matches = [
    r for r in records
    if r.get("evidence_id") == "EV_0167"
]

if len(matches) != 1:
    raise ValueError(
        f"Expected exactly one EV_0167 record, found {len(matches)}."
    )

record = matches[0]

expected = {
    "source_verification_status":
        "SOURCE_CONTEXT_VERIFIED_PENDING_SCIENTIFIC_REVIEW",
    "source_verification_method":
        "MANUAL_ARTICLE_CONTEXT_REVIEW",
    "source_context_verified": True,
    "scientific_review_status":
        "SCIENTIFICALLY_REVIEWED",
}

for field, expected_value in expected.items():
    if record.get(field) != expected_value:
        raise ValueError(
            f"Precondition failed for {field}: "
            f"{record.get(field)!r}"
        )

if backup_path.exists():
    raise FileExistsError(
        f"Backup already exists: {backup_path}"
    )

shutil.copy2(path, backup_path)

old_status = record["source_verification_status"]
record["source_verification_status"] = "SOURCE_CONTEXT_VERIFIED"

with path.open("w", encoding="utf-8") as f:
    json.dump(data, f, indent=2, ensure_ascii=False)
    f.write("\n")

audit = {
    "evidence_id": "EV_0167",
    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    "field_changed": "source_verification_status",
    "old_value": old_status,
    "new_value": "SOURCE_CONTEXT_VERIFIED",
    "reason": (
        "Source context was manually reviewed and the scientific "
        "review status is SCIENTIFICALLY_REVIEWED."
    ),
    "backup_file": str(backup_path),
    "other_metadata_changed": False
}

with audit_path.open("w", encoding="utf-8") as f:
    json.dump(audit, f, indent=2, ensure_ascii=False)
    f.write("\n")

print("EV_0167 SOURCE STATUS CORRECTION COMPLETED")
print("Old status:", old_status)
print("New status:", record["source_verification_status"])
print("Backup:", backup_path)
print("Audit:", audit_path)
print("Other evidence records: unchanged")