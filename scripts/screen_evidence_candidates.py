
import json
import re
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent

INPUT = ROOT / "evaluation" / "evidence_candidates.json"
OUTPUT = ROOT / "evaluation" / "screened_evidence.json"
REPORT = ROOT / "evaluation" / "evidence_screening_report.txt"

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
        "microRNA", "mirna", "expression"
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

METHOD_TERMS = [
    "chi-square test", "fisher's exact test",
    "confidence interval", "statistical analysis",
    "data were analyzed", "sample size",
    "inclusion criteria", "exclusion criteria"
]

FRAGMENT_STARTS = [
    "and ", "but ", "which ", "whereas ",
    "therefore, ", "respectively"
]


def assess(item):
    sentence = item["evidence_sentence"].strip()
    text = sentence.lower()
    topic = item["topic"]

    flags = []
    words = sentence.split()

    if len(words) < 12:
        flags.append("SHORT_SENTENCE")

    if len(words) > 60:
        flags.append("LONG_SENTENCE")

    if not sentence.endswith((".", "?", "!")):
        flags.append("POSSIBLE_TRUNCATION")

    if any(text.startswith(x) for x in FRAGMENT_STARTS):
        flags.append("POSSIBLE_SENTENCE_FRAGMENT")

    if any(term in text for term in METHOD_TERMS):
        flags.append("METHODS_OR_STATISTICS")

    topic_terms = TOPIC_TERMS.get(topic, [])
    topic_match = any(term in text for term in topic_terms)

    if not topic_match:
        flags.append("TOPIC_RELEVANCE_UNCLEAR")

    if re.search(r"^\d+(\.\d+)?\s*%?\s*\(", text):
        flags.append("POSSIBLE_NUMERICAL_FRAGMENT")

    if "figure" in text or "table" in text:
        flags.append("FIGURE_OR_TABLE_REFERENCE")

    reject_flags = {
        "POSSIBLE_TRUNCATION",
        "POSSIBLE_NUMERICAL_FRAGMENT",
        "METHODS_OR_STATISTICS"
    }

    review_flags = {
        "SHORT_SENTENCE",
        "LONG_SENTENCE",
        "POSSIBLE_SENTENCE_FRAGMENT",
        "TOPIC_RELEVANCE_UNCLEAR",
        "FIGURE_OR_TABLE_REFERENCE"
    }

    if any(flag in reject_flags for flag in flags):
        status = "REJECT_LOW_QUALITY"
    elif any(flag in review_flags for flag in flags):
        status = "FLAG_FOR_REVIEW"
    else:
        status = "PASS_INITIAL_SCREEN"

    result = item.copy()
    result["screening_flags"] = flags
    result["topic_keyword_match"] = topic_match
    result["screening_status"] = status

    return result

with INPUT.open("r", encoding="utf-8") as f:
    evidence = json.load(f)

screened = [assess(x) for x in evidence]

with OUTPUT.open("w", encoding="utf-8") as f:
    json.dump(screened, f, indent=2, ensure_ascii=False)

status_counts = Counter(x["screening_status"] for x in screened)
topic_counts = Counter(
    (x["topic"], x["screening_status"]) for x in screened
)

report = [
    "EVIDENCE QUALITY SCREENING REPORT",
    "=" * 45,
    f"Total evidence records: {len(screened)}",
    ""
]

for status, count in sorted(status_counts.items()):
    report.append(f"{status}: {count}")

report.extend(["", "TOPIC DISTRIBUTION:"])

for (topic, status), count in sorted(topic_counts.items()):
    report.append(f"{topic} | {status}: {count}")

report.extend([
    "",
    "NOTE:",
    "Automatic screening is preliminary.",
    "Passing records still require scientific verification."
])

REPORT.write_text("\n".join(report), encoding="utf-8")

print("\n".join(report))
print("\nOutput:", OUTPUT)
print("Report:", REPORT)
