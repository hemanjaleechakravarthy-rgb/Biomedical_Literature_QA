
import json
import shutil
from datetime import datetime
from pathlib import Path

MASTER = Path("evaluation/scientific_evidence_review.json")

# Decisions are based on the source passages and article contexts
# already inspected. These are evidence classifications, not
# claims that the underlying scientific findings are universally true.

DECISIONS = {
    "EV_0029": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "BACKGROUND_IN_REVIEW_PROTOCOL",
        "qa_suitability": "NOT_SUITABLE_AS_STANDALONE_GOLD_EVIDENCE",
        "review_reason": (
            "The passage is background in a systematic-review protocol. "
            "It is not a result from a completed systematic review or experiment."
        ),
    },
    "EV_0089": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "SECONDARY_LITERATURE_ASSOCIATION",
        "qa_suitability": "CONTEXT_ONLY",
        "review_reason": (
            "The passage discusses a previously reported association involving "
            "CRP and NGAL in CAD. Preserve the population and association context; "
            "do not present it as a new finding from this article."
        ),
    },
    "EV_0134": {
        "scientific_decision": "RETAIN_QA_CANDIDATE",
        "scientific_classification": "PRIMARY_CROSS_SECTIONAL_METABOLOMICS_STUDY",
        "qa_suitability": "CANDIDATE_PENDING_QUESTION_AND_ANSWER_VALIDATION",
        "review_reason": (
            "The primary study investigated serum and urinary metabolites in "
            "90 patients with diabetic kidney disease and 20 healthy controls. "
            "The passage describes potential biomarkers, not clinically validated "
            "diagnostic biomarkers. Preserve the study population and exploratory "
            "nature of the findings."
        ),
    },
    "EV_0196": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "SECONDARY_LITERATURE_ASSOCIATION",
        "qa_suitability": "CONTEXT_ONLY",
        "review_reason": (
            "The passage reports microbiota and insulin-resistance relationships "
            "from cited literature. It does not establish causation in the source study."
        ),
    },
    "EV_0220": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "SECONDARY_LITERATURE_ASSOCIATION",
        "qa_suitability": "CONTEXT_ONLY",
        "review_reason": (
            "The age and diabetic peripheral neuropathy association is attributed "
            "to earlier studies in Qatar and China. Retain as secondary context."
        ),
    },
    "EV_0244": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "SECONDARY_LITERATURE_ASSOCIATION",
        "qa_suitability": "CONTEXT_ONLY",
        "review_reason": (
            "The triglyceride-to-HDL-C association with metabolic and blood-pressure "
            "measures is attributed to a previous American study."
        ),
    },
    "EV_0256": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "CITED_PRECLINICAL_COMPONENT_EFFECTS",
        "qa_suitability": "CONTEXT_ONLY",
        "review_reason": (
            "The reported effects of resveratrol and 2-styrene glucoside are cited "
            "component effects. Do not interpret them as established human clinical efficacy."
        ),
    },
    "EV_0258": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "CITED_ANIMAL_STUDY_FINDING",
        "qa_suitability": "CONTEXT_ONLY",
        "review_reason": (
            "The CTRP1 finding comes from a cited rat experiment discussed in a "
            "systematic review. It is animal evidence, not direct human evidence."
        ),
    },
    "EV_0341": {
        "scientific_decision": "RETAIN_CONTEXT_ONLY",
        "scientific_classification": "POPULATION_LIMITED_CLINICAL_EVIDENCE",
        "qa_suitability": "CONTEXT_ONLY",
        "review_reason": (
            "The empagliflozin findings concern HFrEF and acute myocardial infarction "
            "populations. The source review notes insufficient evidence for the "
            "corresponding LVEDV association in T2DM."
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

    # Validate all nine records before making changes.
    for evidence_id, decision in DECISIONS.items():
        if evidence_id not in by_id:
            raise ValueError(f"Missing evidence record: {evidence_id}")

        record = by_id[evidence_id]

        if record.get("source_context_verified") is not True:
            raise ValueError(f"Source verification missing: {evidence_id}")

        if not record.get("verified_source_context"):
            raise ValueError(f"Verified passage missing: {evidence_id}")

        if record.get("scientific_review_status") != "PENDING_SCIENTIFIC_REVIEW":
            raise ValueError(
                f"Unexpected existing review status: {evidence_id}"
            )

    # Create backup.
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = MASTER.with_name(
        f"{MASTER.stem}_before_scientific_review_{timestamp}.json"
    )
    shutil.copy2(MASTER, backup)

    # Apply the reviewed classifications.
    for evidence_id, decision in DECISIONS.items():
        record = by_id[evidence_id]

        for field, value in decision.items():
            record[field] = value

        record["scientific_review_status"] = "SCIENTIFICALLY_REVIEWED"

    # Save atomically.
    temporary = MASTER.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False)
        f.write("\n")

    temporary.replace(MASTER)

    # Reload and validate.
    with MASTER.open(encoding="utf-8") as f:
        saved = json.load(f)

    saved_by_id = {r["evidence_id"]: r for r in saved}

    if len(saved) != 370:
        raise RuntimeError("Master record count changed")

    for evidence_id, decision in DECISIONS.items():
        record = saved_by_id[evidence_id]

        if record["scientific_review_status"] != "SCIENTIFICALLY_REVIEWED":
            raise RuntimeError(f"Review status validation failed: {evidence_id}")

        for field, expected in decision.items():
            if record.get(field) != expected:
                raise RuntimeError(f"Decision validation failed: {evidence_id}")

    print("\nAUTOMATED SCIENTIFIC REVIEW")
    print("=" * 55)
    print("Master records preserved:", len(saved))
    print("Records scientifically classified:", len(DECISIONS))
    print("QA candidates:", sum(
        d["scientific_decision"] == "RETAIN_QA_CANDIDATE"
        for d in DECISIONS.values()
    ))
    print("Context-only records:", sum(
        d["scientific_decision"] == "RETAIN_CONTEXT_ONLY"
        for d in DECISIONS.values()
    ))
    print("Unmodified records:", len(saved) - len(DECISIONS))
    print("Source verification preserved: PASS")
    print("Scientific decision validation: PASS")

    print("\nDECISIONS:")
    for evidence_id in sorted(DECISIONS):
        r = saved_by_id[evidence_id]
        print(
            evidence_id,
            "|",
            r["scientific_decision"],
            "|",
            r["qa_suitability"],
        )

    print("\nBackup:", backup)
    print("Master:", MASTER)
    print("\nRESULT: REVIEW CLASSIFICATIONS SAVED")


if __name__ == "__main__":
    main()
