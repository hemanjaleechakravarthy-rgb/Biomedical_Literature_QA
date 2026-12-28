
import json
import shutil
from datetime import datetime
from pathlib import Path

MASTER = Path("evaluation/scientific_evidence_review.json")
TARGET = "EV_0167"

SOURCE_PASSAGE = (
    "Our findings that expression of the IGFBP2 and PPARG, genes was "
    "altered in adipose tissue further supports this notion. PPARG is a "
    "nuclear receptor that regulates transcription of genes involved in "
    "adipogenesis. Additionally, PPARG also showed differential expression "
    "in the liver, where it regulates a number of genes involved in both "
    "glucose and lipid metabolism."
)

REPLACEMENT_EVIDENCE = (
    "The study reported altered expression of IGFBP2 and PPARG in adipose "
    "tissue, and differential expression of PPARG in the liver."
)

DECISION = {
    "scientific_decision": "RETAIN_QA_CANDIDATE",
    "scientific_classification": "PRIMARY_GENE_EXPRESSION_STUDY",
    "qa_suitability": "CANDIDATE_PENDING_QUESTION_AND_ANSWER_VALIDATION",
    "source_evidence_type": "PRIMARY_GENE_EXPRESSION_FINDING",
    "source_scientific_limitation": (
        "Gene-expression findings from the study; further functional studies "
        "are needed to evaluate the biological mechanisms. Do not infer causation."
    ),
    "verified_evidence_type": "PRIMARY_GENE_EXPRESSION_FINDING",
    "scientific_limitation": (
        "The study reports altered expression of IGFBP2 and PPARG in adipose "
        "tissue and differential expression of PPARG in liver. These findings "
        "do not establish that the genes cause T2DM."
    ),
    "review_reason": (
        "The original extracted sentence was incomplete and could not be "
        "recovered. A replacement finding was identified in the source "
        "article's discussion. The study reports altered IGFBP2 and PPARG "
        "expression in adipose tissue and differential PPARG expression in "
        "liver. Retain as a QA candidate, pending question and answer validation."
    ),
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

    if TARGET not in by_id:
        raise ValueError(f"Missing record: {TARGET}")

    record = by_id[TARGET]

    if record.get("scientific_review_status") != "PENDING_SCIENTIFIC_REVIEW":
        raise ValueError("EV_0167 is not pending review")

    if record.get("pmcid") != "PMC2815699":
        raise ValueError("Unexpected source article")

    if record.get("recovery_status") != "NOT_FOUND_IN_ARTICLE":
        raise ValueError("Unexpected original recovery status")

    if not record.get("original_evidence_sentence"):
        raise ValueError("Original extracted sentence missing")

    if record.get("proposed_question") or record.get("proposed_answer"):
        raise ValueError("Unexpected existing QA content")

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = MASTER.with_name(
        f"{MASTER.stem}_before_ev0167_recovery_{timestamp}.json"
    )
    shutil.copy2(MASTER, backup)

    # Preserve the original extracted sentence for audit history.
    record["evidence_sentence"] = REPLACEMENT_EVIDENCE
    record["recovered_sentence"] = REPLACEMENT_EVIDENCE
    record["recovery_status"] = "REPLACED_WITH_SOURCE_CONTEXT_FINDING"

    record["verified_source_context"] = SOURCE_PASSAGE
    record["source_context_verified"] = True
    record["source_verification_method"] = "MANUAL_ARTICLE_CONTEXT_REVIEW"
    record["source_verification_status"] = "SOURCE_CONTEXT_VERIFIED_PENDING_SCIENTIFIC_REVIEW"

    for field, value in DECISION.items():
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
    result = saved_by_id[TARGET]

    if len(saved) != 370:
        raise RuntimeError("Master record count changed")

    if result["original_evidence_sentence"] != (
        "of the 21 genes which are associated with t2dm and related traits "
        "using geneminer in contrast to 12 ( 57 % ) using our approach "
        "( additional file 1 : supplemental table s2 )."
    ):
        raise RuntimeError("Original extracted sentence was not preserved")

    if result["verified_source_context"] != SOURCE_PASSAGE:
        raise RuntimeError("Source passage validation failed")

    for field, expected in DECISION.items():
        if result.get(field) != expected:
            raise RuntimeError(f"Validation failed: {field}")

    if result["scientific_review_status"] != "SCIENTIFICALLY_REVIEWED":
        raise RuntimeError("Scientific review status validation failed")

    if result["proposed_question"] or result["proposed_answer"]:
        raise RuntimeError("QA fields should remain empty pending validation")

    print("\nEV_0167 SOURCE RECOVERY")
    print("=" * 55)
    print("Master records preserved:", len(saved))
    print("Original extracted sentence preserved: PASS")
    print("Replacement source context recorded: PASS")
    print("Scientific classification: PASS")
    print("QA candidate pending validation: PASS")
    print("Proposed question/answer left empty: PASS")
    print("Scientific limitation recorded: PASS")
    print("Backup:", backup)
    print("RESULT: EV_0167 RECOVERED AND REVIEWED")


if __name__ == "__main__":
    main()
