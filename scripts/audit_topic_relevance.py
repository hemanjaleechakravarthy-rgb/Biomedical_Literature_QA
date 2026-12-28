
import json
import csv
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent
CANDIDATES = ROOT / "evaluation/evidence_candidates.json"
MASTER = ROOT / "evaluation/scientific_evidence_review.json"

OUTPUT = ROOT / "evaluation/topic_relevance_audit.json"
CSV_OUTPUT = ROOT / "evaluation/topic_relevance_review.csv"
REPORT = ROOT / "evaluation/topic_relevance_report.txt"

TOPIC_TERMS = {
    "beta_cell_dysfunction": [
        "beta cell", "β cell", "insulin secretion",
        "pancreatic islet", "apoptosis"
    ],
    "cardiovascular": [
        "cardiovascular", "atherosclerosis", "myocardial",
        "heart failure", "coronary", "vascular"
    ],
    "diabetes_complications": [
        "nephropathy", "retinopathy", "neuropathy",
        "kidney", "renal", "complication"
    ],
    "genetics_epigenetics": [
        "gene", "genetic", "epigenetic", "methylation",
        "microrna", "mirna", "expression"
    ],
    "inflammation": [
        "inflammation", "inflammatory", "cytokine",
        "tnf", "il-6", "macrophage"
    ],
    "insulin_resistance": [
        "insulin resistance", "insulin sensitivity",
        "glucose uptake", "insulin signaling"
    ],
    "oxidative_stress": [
        "oxidative stress", "oxidative damage",
        "reactive oxygen", "ros", "antioxidant"
    ],
    "treatment": [
        "treatment", "therapy", "therapeutic",
        "metformin", "inhibitor", "supplement",
        "drug", "intervention"
    ]
}


def matched_topics(text):
    text = text.lower()
    return [
        topic
        for topic, terms in TOPIC_TERMS.items()
        if any(term in text for term in terms)
    ]


def main():
    candidates = json.loads(CANDIDATES.read_text(encoding="utf-8"))
    master_records = json.loads(MASTER.read_text(encoding="utf-8"))

    master = {r["evidence_id"]: r for r in master_records}

    if len(candidates) != 370:
        raise ValueError("Unexpected candidate count")

    if len(master) != len(master_records):
        raise ValueError("Duplicate master evidence IDs")

    results = []

    for item in candidates:
        eid = item["evidence_id"]

        if eid not in master:
            raise ValueError(f"Missing master record: {eid}")

        record = master[eid]

        sentence = item.get("evidence_sentence", "")
        title = item.get("title", "")
        assigned = item.get("topic", "")

        sentence_topics = matched_topics(sentence)
        title_topics = matched_topics(title)
        all_topics = matched_topics(title + " " + sentence)

        confirmed = (
            record.get("topic_relevance_status")
            == "TOPIC_MISMATCH_CONFIRMED"
        )

        assigned_match = assigned in all_topics
        other_matches = [
            t for t in all_topics if t != assigned
        ]

        if confirmed:
            status = "CONFIRMED_TOPIC_MISMATCH"
        elif assigned_match:
            status = "ASSIGNED_TOPIC_KEYWORD_FOUND"
        elif other_matches:
            status = "POSSIBLE_TOPIC_MISMATCH"
        else:
            status = "TOPIC_RELEVANCE_UNCLEAR"

        result = {
            "evidence_id": eid,
            "pmcid": item.get("pmcid"),
            "title": title,
            "article_type": item.get("article_type"),
            "assigned_topic": assigned,
            "sentence_topic_matches": sentence_topics,
            "title_topic_matches": title_topics,
            "all_topic_matches": all_topics,
            "other_topic_matches": other_matches,
            "topic_audit_status": status,
            "source_context_verified": record.get(
                "source_context_verified"
            ),
            "scientific_review_status": record.get(
                "scientific_review_status"
            ),
            "scientific_decision": record.get(
                "scientific_decision"
            ),
            "qa_suitability": record.get("qa_suitability"),
            "evidence_sentence": sentence
        }

        results.append(result)

    OUTPUT.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    fields = [
        "evidence_id", "pmcid", "title", "article_type",
        "assigned_topic", "all_topic_matches",
        "other_topic_matches", "topic_audit_status",
        "source_context_verified", "scientific_review_status",
        "scientific_decision", "qa_suitability"
    ]

    with CSV_OUTPUT.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()

        for r in results:
            row = r.copy()
            for key in ["all_topic_matches", "other_topic_matches"]:
                row[key] = "; ".join(row[key])
            writer.writerow({k: row.get(k) for k in fields})

    counts = Counter(r["topic_audit_status"] for r in results)

    report = [
        "TOPIC RELEVANCE AUDIT",
        "=" * 55,
        f"Total records: {len(results)}",
        ""
    ]

    for status, count in sorted(counts.items()):
        report.append(f"{status}: {count}")

    report.extend(["", "TOPIC DISTRIBUTION:"])

    for topic in TOPIC_TERMS:
        subset = [
            r for r in results if r["assigned_topic"] == topic
        ]
        report.append(
            f"{topic}: {len(subset)} records"
        )

    report.extend([
        "",
        "IMPORTANT:",
        "Keyword matching is preliminary.",
        "Possible mismatches require scientific review.",
        "No scientific decisions were changed.",
        "No evidence records were rejected."
    ])

    REPORT.write_text("\n".join(report), encoding="utf-8")

    print("\n".join(report))
    print("\nJSON:", OUTPUT)
    print("CSV:", CSV_OUTPUT)
    print("REPORT:", REPORT)
    print("VALIDATION:", "PASS" if len(results) == 370 else "FAIL")


if __name__ == "__main__":
    main()
