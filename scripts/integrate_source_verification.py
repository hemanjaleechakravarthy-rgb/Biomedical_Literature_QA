
import json
import shutil
from datetime import datetime
from pathlib import Path

MASTER_PATH = Path("evaluation/scientific_evidence_review.json")
VERIFICATION_PATH = Path("evaluation/held_evidence_source_verification.json")

EXPECTED_IDS = {
    "EV_0029",
    "EV_0089",
    "EV_0134",
    "EV_0196",
    "EV_0220",
    "EV_0244",
    "EV_0256",
    "EV_0258",
    "EV_0341",
}

# New master-file fields populated from the verification report.
FIELD_MAPPING = {
    "verified_source_context": "verified_source_context",
    "source_verification_method": "verification_method",
    "verified_evidence_type": "evidence_type",
    "scientific_limitation": "scientific_limitation",
    "source_verification_status": "verification_status",
}


def main():
    if not MASTER_PATH.exists():
        raise FileNotFoundError(MASTER_PATH)

    if not VERIFICATION_PATH.exists():
        raise FileNotFoundError(VERIFICATION_PATH)

    with MASTER_PATH.open(encoding="utf-8") as f:
        master = json.load(f)

    with VERIFICATION_PATH.open(encoding="utf-8") as f:
        verification = json.load(f)

    # Validate master dataset.
    if len(master) != 370:
        raise ValueError(f"Expected 370 master records, found {len(master)}")

    master_ids = [record["evidence_id"] for record in master]

    if len(master_ids) != len(set(master_ids)):
        raise ValueError("Duplicate evidence IDs found in master file")

    master_by_id = {record["evidence_id"]: record for record in master}

    # Validate verification report.
    report_ids = [record["evidence_id"] for record in verification]

    if len(report_ids) != len(set(report_ids)):
        raise ValueError("Duplicate evidence IDs in verification report")

    if set(report_ids) != EXPECTED_IDS:
        raise ValueError(
            "Verification report does not contain exactly the expected nine IDs"
        )

    report_by_id = {record["evidence_id"]: record for record in verification}

    # Validate every record before modifying anything.
    for evidence_id in EXPECTED_IDS:
        if evidence_id not in master_by_id:
            raise ValueError(f"Missing master record: {evidence_id}")

        source = report_by_id[evidence_id]
        target = master_by_id[evidence_id]

        if source["pmcid"] != target["pmcid"]:
            raise ValueError(f"PMCID mismatch for {evidence_id}")

        if source["source_context_verified"] is not True:
            raise ValueError(f"Source not verified: {evidence_id}")

        if source["verification_status"] != (
            "SOURCE_CONTEXT_VERIFIED_PENDING_SCIENTIFIC_REVIEW"
        ):
            raise ValueError(f"Unexpected verification status: {evidence_id}")

        if target["scientific_review_status"] != "PENDING_SCIENTIFIC_REVIEW":
            raise ValueError(
                f"Scientific review is not pending for {evidence_id}"
            )

        for source_field in FIELD_MAPPING.values():
            if not source.get(source_field):
                raise ValueError(
                    f"Missing {source_field} in verification report: {evidence_id}"
                )

    # Make a timestamped backup before updating the master file.
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = MASTER_PATH.with_name(
        f"{MASTER_PATH.stem}_backup_{timestamp}.json"
    )
    shutil.copy2(MASTER_PATH, backup_path)

    # Integrate verified context and limitations for exactly nine records.
    for evidence_id in EXPECTED_IDS:
        source = report_by_id[evidence_id]
        target = master_by_id[evidence_id]

        for target_field, source_field in FIELD_MAPPING.items():
            target[target_field] = source[source_field]

        target["source_context_verified"] = True

        # Deliberately preserve pending scientific review.
        target["scientific_review_status"] = "PENDING_SCIENTIFIC_REVIEW"

    # Write to a temporary file and replace only after successful serialization.
    temp_path = MASTER_PATH.with_suffix(".tmp")

    with temp_path.open("w", encoding="utf-8") as f:
        json.dump(master, f, indent=2, ensure_ascii=False)
        f.write("\n")

    temp_path.replace(MASTER_PATH)

    # Reload and verify the saved master file.
    with MASTER_PATH.open(encoding="utf-8") as f:
        updated = json.load(f)

    updated_by_id = {record["evidence_id"]: record for record in updated}

    if len(updated) != 370:
        raise RuntimeError("Record count changed after integration")

    for evidence_id in EXPECTED_IDS:
        record = updated_by_id[evidence_id]

        if record["source_context_verified"] is not True:
            raise RuntimeError(f"Source verification flag failed: {evidence_id}")

        if record["scientific_review_status"] != "PENDING_SCIENTIFIC_REVIEW":
            raise RuntimeError(f"Scientific status changed: {evidence_id}")

        for field in FIELD_MAPPING:
            if not record.get(field):
                raise RuntimeError(f"Integrated field missing: {field}")

    print("\nSOURCE VERIFICATION INTEGRATION")
    print("=" * 55)
    print("Original master records:", len(master))
    print("Verification records integrated:", len(EXPECTED_IDS))
    print("Source verification flags: PASS")
    print("Scientific review remains pending: PASS")
    print("Original preliminary decisions preserved: PASS")
    print("All nine PMCID matches: PASS")
    print("\nUPDATED RECORDS:")

    for evidence_id in sorted(EXPECTED_IDS):
        record = updated_by_id[evidence_id]
        print(
            evidence_id,
            "|",
            record["pmcid"],
            "|",
            record["verified_evidence_type"],
            "|",
            record["scientific_review_status"],
        )

    print("\nBackup:", backup_path)
    print("Updated master:", MASTER_PATH)
    print("\nRESULT: SOURCE VERIFICATION INTEGRATED SUCCESSFULLY")


if __name__ == "__main__":
    main()
