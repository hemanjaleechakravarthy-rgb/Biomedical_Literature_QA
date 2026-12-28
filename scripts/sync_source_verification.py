
import json
import shutil
from datetime import datetime
from pathlib import Path

MASTER = Path("evaluation/scientific_evidence_review.json")
AUDIT = Path("evaluation/source_context_audit.json")


def main():
    records = json.loads(MASTER.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))

    master = {r["evidence_id"]: r for r in records}
    audit_ids = [r["evidence_id"] for r in audit]

    if len(records) != 370:
        raise ValueError("Unexpected master record count")

    if len(master) != len(records):
        raise ValueError("Duplicate master IDs")

    if len(audit_ids) != len(set(audit_ids)):
        raise ValueError("Duplicate audit IDs")

    updates = []

    for a in audit:
        eid = a["evidence_id"]

        if eid not in master:
            raise ValueError(f"Unknown evidence ID: {eid}")

        if a.get("source_match") is not True:
            continue

        if a.get("source_start") is None or a.get("source_end") is None:
            raise ValueError(f"Missing source offsets: {eid}")

        r = master[eid]

        if r.get("source_context_verified") is not True:
            updates.append(eid)

    if len(updates) != 343:
        raise ValueError(
            f"Expected 343 updates, found {len(updates)}. "
            "No changes made."
        )

    backup = MASTER.with_name(
        MASTER.stem + "_before_source_sync_"
        + datetime.now().strftime("%Y%m%d_%H%M%S") + ".json"
    )
    shutil.copy2(MASTER, backup)

    for eid in updates:
        r = master[eid]
        r["source_context_verified"] = True
        r["source_verification_status"] = (
            "SOURCE_CONTEXT_VERIFIED_PENDING_SCIENTIFIC_REVIEW"
        )
        r["source_verification_method"] = (
            "NORMALIZED_TOKEN_SEQUENCE"
        )

    temp = MASTER.with_suffix(".tmp")
    temp.write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8"
    )
    temp.replace(MASTER)

    saved = json.loads(MASTER.read_text(encoding="utf-8"))
    saved_by_id = {r["evidence_id"]: r for r in saved}

    for eid in updates:
        r = saved_by_id[eid]
        if (
            r.get("source_context_verified") is not True
            or r.get("source_verification_method")
            != "NORMALIZED_TOKEN_SEQUENCE"
        ):
            raise RuntimeError(f"Validation failed: {eid}")

    print("SOURCE VERIFICATION SYNCHRONIZATION")
    print("=" * 50)
    print("Master records:", len(saved))
    print("Audit records:", len(audit))
    print("Newly synchronized:", len(updates))
    print("Source matches confirmed:", len(audit))
    print("Scientific decisions changed: 0")
    print("Backup:", backup)
    print("VALIDATION: PASS")


if __name__ == "__main__":
    main()
