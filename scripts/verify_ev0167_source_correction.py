import json
from pathlib import Path

current_path = Path("evaluation/scientific_evidence_review.json")
backup_path = Path(
    "evaluation/scientific_evidence_review_before_EV0167_correction.json"
)

with current_path.open(encoding="utf-8") as f:
    current = json.load(f)

with backup_path.open(encoding="utf-8") as f:
    backup = json.load(f)

def get_records(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for value in data.values():
            if isinstance(value, list):
                return value
    raise ValueError("Evidence records not found.")

current_records = get_records(current)
backup_records = get_records(backup)

current_matches = [
    r for r in current_records if r.get("evidence_id") == "EV_0167"
]
backup_matches = [
    r for r in backup_records if r.get("evidence_id") == "EV_0167"
]

assert len(current_matches) == 1
assert len(backup_matches) == 1

assert (
    current_matches[0]["source_verification_status"]
    == "SOURCE_CONTEXT_VERIFIED"
)

assert (
    backup_matches[0]["source_verification_status"]
    == "SOURCE_CONTEXT_VERIFIED_PENDING_SCIENTIFIC_REVIEW"
)

# Restore the original status in a copy of the current data.
# It should then match the backup exactly.
import copy

restored = copy.deepcopy(current)
restored_records = get_records(restored)

for record in restored_records:
    if record.get("evidence_id") == "EV_0167":
        record["source_verification_status"] = (
            "SOURCE_CONTEXT_VERIFIED_PENDING_SCIENTIFIC_REVIEW"
        )

assert restored == backup, (
    "Unexpected differences found beyond the intended EV_0167 field."
)

print("EV_0167 CORRECTION VALIDATION PASSED")
print("Updated status: SOURCE_CONTEXT_VERIFIED")
print("Backup status: original pending status")
print("All other metadata and evidence records: UNCHANGED")
print("Backup integrity: VERIFIED")