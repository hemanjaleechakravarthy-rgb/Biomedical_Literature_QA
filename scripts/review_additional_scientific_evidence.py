
import json
import shutil
from datetime import datetime
from pathlib import Path

MASTER = Path("evaluation/scientific_evidence_review.json")

DECISIONS = {
    "EV_0068": {
        "scientific_decision": "REJECT_AS_STANDALONE",
        "scientific_classification": "UNVERIFIED_SECONDARY_LITERATURE_EXTRACTION",
        "qa_suitability": "NOT_SUITABLE_AS_STANDALONE_GOLD_EVIDENCE",
        "scientific_limitation": (
            "The extracted sentence was not located in the source article. "
            "The inspected article findings concern carotid plaque characteristics "
            "and acute cerebral infarction, not the extracted Alonso statement."
        ),
        "review_reason": (
            "Reject this extracted sentence as standalone evidence. It describes "
            "a previously reported association and was not recovered from the "
            "source article. Do not attribute it to the source study."
        ),
    },
    "EV_0093": {
        "scientific_decision": "REJECT_AS_STANDALONE",
        "scientific_classification": "UNVERIFIED_SECONDARY_LITERATURE_EXTRACTION",
        "qa_suitability": "NOT_SUITABLE_AS_STANDALONE_GOLD_EVIDENCE",
        "scientific_limitation": (
            "The extracted sentence was not located in the source article and "
            "describes associations reported in other populations. The source "
            "study's own finding concerns Slovenian subjects with T2DM."
        ),
        "review_reason": (
            "Reject this extracted sentence as standalone evidence. It summarizes "
            "previous population studies rather than the source study's own result. "
            "Do not generalize the Slovenian study to other populations."
        ),
    },
    "EV_0280": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "BACKGROUND_MULTIMORBIDITY_DEFINITION",
        "qa_suitability": "CONTEXT_ONLY",
        "scientific_limitation": (
            "Background definition and general consequences of multimorbidity; "
            "not a standalone finding about T2DM-specific outcomes."
        ),
        "review_reason": (
            "Retain as background context. The passage defines multimorbidity "
            "and describes its general consequences. The article's own findings "
            "about comorbidity prevalence should be treated separately."
        ),
    },
}


def main():
    if not MASTER.exists():
        raise FileNotFoundError(MASTER)

    with MASTER.open(encoding="utf-8") as f:
        records = json.load(f)

    if len(records) != 370:
        raise ValueError(f"Expected 370 records; found {len(records)}")

    by_id = {r["evidence_id"]: r for r in records}

    if len(by_id) != len(records):
        raise ValueError("Duplicate evidence IDs detected")

    for evidence_id in DECISIONS:
        if evidence_id not in by_id:
            raise ValueError(f"Missing record: {evidence_id}")

        record = by_id[evidence_id]

        if record.get("scientific_review_status") != "PENDING_SCIENTIFIC_REVIEW":
            raise ValueError(f"Unexpected review status: {evidence_id}")

        if record.get("source_context_verified") is not True:
            raise ValueError(f"Source context inspection missing: {evidence_id}")

    # EV_0167 must remain pending until its replacement evidence is recovered.
    if by_id["EV_0167"].get("scientific_review_status") != "PENDING_SCIENTIFIC_REVIEW":
        raise ValueError("EV_0167 must remain pending")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = MASTER.with_name(
        f"{MASTER.stem}_before_additional_review_{timestamp}.json"
    )
    shutil.copy2(MASTER, backup)

    for evidence_id, decision in DECISIONS.items():
        record = by_id[evidence_id]

        for field, value in decision.items():
            record[field] = value

        record["scientific_review_status"] = "SCIENTIFICALLY_REVIEWED"

    temporary = MASTER.with_suffix(".tmp")

    with temporary.open("w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
        f.write("\n")

    temporary.replace(MASTER)

    with MASTER.open(encoding="utf-8") as f:
        saved = json.load(f)

    saved_by_id = {r["evidence_id"]: r for r in saved}

    if len(saved) != 370:
        raise RuntimeError("Master record count changed")

    for evidence_id, decision in DECISIONS.items():
        record = saved_by_id[evidence_id]

        if record["scientific_review_status"] != "SCIENTIFICALLY_REVIEWED":
            raise RuntimeError(f"Status validation failed: {evidence_id}")

        for field, expected in decision.items():
            if record.get(field) != expected:
                raise RuntimeError(f"Decision validation failed: {evidence_id}")

    if saved_by_id["EV_0167"]["scientific_review_status"] != "PENDING_SCIENTIFIC_REVIEW":
        raise RuntimeError("EV_0167 was unexpectedly modified")

    print("\nADDITIONAL SCIENTIFIC REVIEW")
    print("=" * 55)
    print("Master records:", len(saved))
    print("Newly reviewed:", len(DECISIONS))
    print("Rejected as standalone:", 2)
    print("Retained context-only:", 1)
    print("EV_0167 remains pending: PASS")
    print("Existing records preserved: PASS")
    print("Decision validation: PASS")
    print("\nBackup:", backup)
    print("RESULT: REVIEW CLASSIFICATIONS SAVED")


if __name__ == "__main__":
    main()
