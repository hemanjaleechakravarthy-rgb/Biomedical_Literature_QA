
import json
from pathlib import Path
from collections import Counter

BASE_DIR = Path(__file__).resolve().parent.parent
EVALUATION_DIR = BASE_DIR / "evaluation"

RECOVERED_FILE = EVALUATION_DIR / "recovered_evidence.json"
DECISIONS_FILE = EVALUATION_DIR / "flagged_evidence_decisions.json"

OUTPUT_FILE = EVALUATION_DIR / "scientific_evidence_review.json"
REPORT_FILE = EVALUATION_DIR / "scientific_evidence_review_report.txt"


def load_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def main():
    recovered = load_json(RECOVERED_FILE)
    decisions = load_json(DECISIONS_FILE)

    # Support either a direct list or a dictionary containing records.
    if isinstance(recovered, dict):
        recovered = recovered.get("records", recovered.get("evidence", []))

    if isinstance(decisions, dict):
        decisions = decisions.get("decisions", decisions.get("records", []))

    if not isinstance(recovered, list) or not isinstance(decisions, list):
        raise ValueError("Input JSON files must contain lists of records.")

    decision_map = {}

    for decision in decisions:
        evidence_id = decision.get("evidence_id")
        if not evidence_id:
            raise ValueError("A decision record is missing evidence_id.")

        if evidence_id in decision_map:
            raise ValueError(f"Duplicate decision for {evidence_id}")

        decision_map[evidence_id] = decision

    combined = []
    seen_ids = set()

    for record in recovered:
        evidence_id = record.get("evidence_id")

        if not evidence_id:
            raise ValueError("A recovered evidence record is missing evidence_id.")

        if evidence_id in seen_ids:
            raise ValueError(f"Duplicate recovered evidence ID: {evidence_id}")

        seen_ids.add(evidence_id)

        decision = decision_map.get(evidence_id, {})
        preliminary_decision = decision.get("decision", "NOT_FLAGGED")

        source_verified = decision.get("source_context_verified", False)
        recovery_status = record.get("recovery_status", "UNKNOWN")

        if preliminary_decision == "REJECT_AS_STANDALONE":
            review_status = "REJECTED_AS_STANDALONE"

        elif (
            recovery_status == "NOT_FOUND_IN_ARTICLE"
            and not source_verified
        ):
            review_status = "HOLD_FOR_SOURCE_VERIFICATION"

        else:
            review_status = "PENDING_SCIENTIFIC_REVIEW"

        combined_record = dict(record)

        combined_record["preliminary_decision"] = preliminary_decision
        combined_record["preliminary_reason"] = decision.get("reason", "")
        combined_record["source_context_verified"] = source_verified
        combined_record["scientific_review_status"] = review_status

        combined.append(combined_record)

    # Every decision must correspond to a recovered evidence record.
    unmatched_decisions = set(decision_map) - seen_ids

    if unmatched_decisions:
        raise ValueError(
            "Decisions without matching evidence records: "
            + ", ".join(sorted(unmatched_decisions))
        )

    counts = Counter(
        item["scientific_review_status"] for item in combined
    )

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(combined, file, indent=2, ensure_ascii=False)

    report_lines = [
        "SCIENTIFIC EVIDENCE REVIEW DATASET",
        "=============================================",
        f"Total evidence records: {len(combined)}",
        f"Flagged decisions applied: {len(decision_map)}",
        f"Pending scientific review: {counts['PENDING_SCIENTIFIC_REVIEW']}",
        f"Held for source verification: {counts['HOLD_FOR_SOURCE_VERIFICATION']}",
        f"Rejected as standalone: {counts['REJECTED_AS_STANDALONE']}",
        "",
        "PRELIMINARY DECISIONS",
    ]

    preliminary_counts = Counter(
        item["preliminary_decision"] for item in combined
    )

    for status, count in sorted(preliminary_counts.items()):
        report_lines.append(f"{status}: {count}")

    report_lines.extend([
        "",
        "NOTE:",
        "Passing automated checks does not establish scientific validity.",
        "All retained records require scientific review before gold QA use.",
    ])

    report = "\n".join(report_lines)

    REPORT_FILE.write_text(report, encoding="utf-8")

    print(report)
    print(f"\nDataset: {OUTPUT_FILE}")
    print(f"Report: {REPORT_FILE}")


if __name__ == "__main__":
    main()
