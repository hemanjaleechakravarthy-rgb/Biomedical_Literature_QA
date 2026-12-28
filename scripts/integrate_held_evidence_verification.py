
import json
import shutil
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
EVAL = BASE / "evaluation"

MASTER_FILE = EVAL / "scientific_evidence_review.json"
VERIFICATION_FILE = EVAL / "held_evidence_source_verification.json"
BACKUP_FILE = EVAL / "scientific_evidence_review.pre_source_verification_backup.json"
TEMP_FILE = EVAL / "scientific_evidence_review.tmp.json"


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def main():
    if not MASTER_FILE.exists():
        raise FileNotFoundError(MASTER_FILE)

    if not VERIFICATION_FILE.exists():
        raise FileNotFoundError(VERIFICATION_FILE)

    master = load_json(MASTER_FILE)
    verified_records = load_json(VERIFICATION_FILE)

    if not isinstance(master, list):
        raise ValueError("Master evidence file must contain a JSON list.")

    if not isinstance(verified_records, list):
        raise ValueError("Verification file must contain a JSON list.")

    original_count = len(master)

    master_map = {}
    for record in master:
        evidence_id = record.get("evidence_id")

        if not evidence_id:
            raise ValueError("Master contains a record without evidence_id.")

        if evidence_id in master_map:
            raise ValueError(f"Duplicate master evidence ID: {evidence_id}")

        master_map[evidence_id] = record

    verification_map = {}

    for record in verified_records:
        evidence_id = record.get("evidence_id")

        if not evidence_id:
            raise ValueError("Verification record missing evidence_id.")

        if evidence_id in verification_map:
            raise ValueError(
                f"Duplicate verification ID: {evidence_id}"
            )

        if record.get("source_context_verified") is not True:
            raise ValueError(
                f"{evidence_id} is not marked source verified."
            )

        expected_status = (
            "SOURCE_CONTEXT_VERIFIED_PENDING_SCIENTIFIC_REVIEW"
        )

        if record.get("verification_status") != expected_status:
            raise ValueError(
                f"Unexpected verification status for {evidence_id}"
            )

        verification_map[evidence_id] = record

    if len(verification_map) != 9:
        raise ValueError(
            f"Expected 9 verification records, found {len(verification_map)}"
        )

    if not set(verification_map).issubset(master_map):
        missing = set(verification_map) - set(master_map)
        raise ValueError(f"Evidence IDs missing from master: {missing}")

    # Validate all nine records before changing anything.
    for evidence_id, verification in verification_map.items():
        original = master_map[evidence_id]

        if original.get("pmcid") != verification.get("pmcid"):
            raise ValueError(
                f"PMCID mismatch for {evidence_id}: "
                f"{original.get('pmcid')} != {verification.get('pmcid')}"
            )

        current_status = original.get("scientific_review_status")

        allowed_statuses = {
            "HOLD_FOR_SOURCE_VERIFICATION",
            "PENDING_SCIENTIFIC_REVIEW"
        }

        if current_status not in allowed_statuses:
            raise ValueError(
                f"Unexpected scientific review status for "
                f"{evidence_id}: {current_status}"
            )

        if not verification.get("verified_source_context"):
            raise ValueError(
                f"Missing verified source context for {evidence_id}"
            )

    # Preserve the original master file before the first modification.
    if not BACKUP_FILE.exists():
        shutil.copy2(MASTER_FILE, BACKUP_FILE)

    # Integrate source-verification details without deleting
    # or replacing original evidence fields.
    for evidence_id, verification in verification_map.items():
        original = master_map[evidence_id]

        original["source_context_verified"] = True
        original["verified_source_context"] = (
            verification["verified_source_context"]
        )
        original["source_evidence_type"] = (
            verification["evidence_type"]
        )
        original["source_scientific_limitation"] = (
            verification["scientific_limitation"]
        )
        original["source_verification_method"] = (
            verification["verification_method"]
        )
        original["source_verification_status"] = (
            "SOURCE_CONTEXT_VERIFIED"
        )

        # Source verification is complete, but scientific review
        # is deliberately still pending.
        original["scientific_review_status"] = (
            "PENDING_SCIENTIFIC_REVIEW"
        )

    if len(master) != original_count:
        raise ValueError("Master record count unexpectedly changed.")

    # Confirm all nine records were updated correctly.
    for evidence_id in verification_map:
        record = master_map[evidence_id]

        if record.get("source_context_verified") is not True:
            raise ValueError(f"Integration check failed: {evidence_id}")

        if record.get("scientific_review_status") != (
            "PENDING_SCIENTIFIC_REVIEW"
        ):
            raise ValueError(
                f"Scientific review status check failed: {evidence_id}"
            )

    # Write to a temporary file first, then replace the master file.
    TEMP_FILE.write_text(
        json.dumps(master, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    json.loads(TEMP_FILE.read_text(encoding="utf-8"))
    TEMP_FILE.replace(MASTER_FILE)

    print("\nEVIDENCE SOURCE VERIFICATION INTEGRATION")
    print("=" * 50)
    print("Original master records:", original_count)
    print("Verified records integrated:", len(verification_map))
    print("Other records preserved:", original_count - len(verification_map))
    print("Final master records:", len(master))
    print("Source verification: COMPLETE")
    print("Scientific review: STILL PENDING for all 9")
    print("\nUpdated master:", MASTER_FILE)
    print("Backup:", BACKUP_FILE)
    print("\nRESULT: INTEGRATION SUCCESSFUL")


if __name__ == "__main__":
    main()
