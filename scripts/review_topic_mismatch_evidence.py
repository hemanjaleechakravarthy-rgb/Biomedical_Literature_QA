import json
import shutil
from datetime import datetime
from pathlib import Path

MASTER = Path("evaluation/scientific_evidence_review.json")
AUDIT = Path("evaluation/source_context_audit.json")

DECISIONS = {
    "EV_0303": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "PRIMARY_CROSS_SECTIONAL_CLINICAL_ASSOCIATION",
        "scientific_review_status": "SCIENTIFICALLY_REVIEWED",
        "qa_suitability": "NOT_SUITABLE_AS_STANDALONE_GOLD_EVIDENCE",
        "topic_relevance_status": "TOPIC_MISMATCH_CONFIRMED",
        "topic_relevance_reason": (
            "The source study investigates bone mineral content and "
            "sarcopenia in hospitalized T2DM patients. The extracted "
            "correlation finding does not establish an oxidative-stress "
            "relationship."
        ),
        "scientific_limitation": (
            "Cross-sectional clinical associations do not establish "
            "causality. The finding is unrelated to the assigned "
            "oxidative_stress topic."
        ),
        "review_reason": (
            "The passage is an original result from a cross-sectional "
            "clinical study, but it does not address oxidative stress. "
            "Retain as context only and exclude from oxidative-stress "
            "gold QA evidence."
        ),
    },
    "EV_0316": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "BIBLIOMETRIC_ANALYSIS_FINDING",
        "scientific_review_status": "SCIENTIFICALLY_REVIEWED",
        "qa_suitability": "NOT_SUITABLE_AS_STANDALONE_GOLD_EVIDENCE",
        "topic_relevance_status": "TOPIC_MISMATCH_CONFIRMED",
        "topic_relevance_reason": (
            "The source article is a bibliometric analysis of research "
            "on depression and T2DM comorbidity. Publication output "
            "by country is not an oxidative-stress finding."
        ),
        "scientific_limitation": (
            "Bibliometric publication counts describe research activity, "
            "not biological mechanisms or clinical treatment effects. "
            "The finding is unrelated to the assigned oxidative_stress topic."
        ),
        "review_reason": (
            "The passage reports a bibliometric observation from the "
            "source article. Retain as research-landscape context only "
            "and exclude from oxidative-stress gold QA evidence."
        ),
    },
}


def main():
    if not MASTER.exists() or not AUDIT.exists():
        raise FileNotFoundError("Master or source-context audit file missing")

    records = json.loads(MASTER.read_text(encoding="utf-8"))
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))

    if len(records) != 370:
        raise ValueError(f"Expected 370 master records, found {len(records)}")

    by_id = {r["evidence_id"]: r for r in records}
    audit_by_id = {r["evidence_id"]: r for r in audit}

    if len(by_id) != len(records):
        raise ValueError("Duplicate master evidence IDs")

    for evidence_id in DECISIONS:
        if evidence_id not in by_id or evidence_id not in audit_by_id:
            raise ValueError(f"Missing evidence or audit record: {evidence_id}")

        record = by_id[evidence_id]
        audit_record = audit_by_id[evidence_id]

        if record["scientific_review_status"] != "PENDING_SCIENTIFIC_REVIEW":
            raise ValueError(f"Unexpected review status: {evidence_id}")

        if audit_record.get("source_match") is not True:
            raise ValueError(f"Source match not verified: {evidence_id}")

        if audit_record.get("source_start") is None:
            raise ValueError(f"Source offset missing: {evidence_id}")

        if audit_record.get("source_end") is None:
            raise ValueError(f"Source end offset missing: {evidence_id}")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = MASTER.with_name(
        f"{MASTER.stem}_before_topic_mismatch_review_{timestamp}.json"
    )
    shutil.copy2(MASTER, backup)

    for evidence_id, decision in DECISIONS.items():
        record = by_id[evidence_id]

        record.update(decision)
        record["source_context_verified"] = True
        record["source_verification_status"] = "SOURCE_CONTEXT_VERIFIED"
        record["source_verification_method"] = "NORMALIZED_TOKEN_SEQUENCE"

    temporary = MASTER.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(records, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8"
    )
    temporary.replace(MASTER)

    saved = json.loads(MASTER.read_text(encoding="utf-8"))
    saved_by_id = {r["evidence_id"]: r for r in saved}

    if len(saved) != 370:
        raise RuntimeError("Master record count changed")

    for evidence_id, decision in DECISIONS.items():
        record = saved_by_id[evidence_id]

        for field, expected in decision.items():
            if record.get(field) != expected:
                raise RuntimeError(f"Validation failed: {evidence_id} {field}")

        if record.get("source_context_verified") is not True:
            raise RuntimeError(f"Source verification failed: {evidence_id}")

    print("TOPIC MISMATCH SCIENTIFIC REVIEW")
    print("=" * 55)
    print("Master records:", len(saved))
    print("Newly reviewed:", len(DECISIONS))
    print("Source contexts verified:", len(DECISIONS))
    print("Topic mismatches confirmed:", len(DECISIONS))
    print("Gold QA candidates added: 0")
    print("Backup:", backup)
    print("VALIDATION: PASS")


if __name__ == "__main__":
    main()