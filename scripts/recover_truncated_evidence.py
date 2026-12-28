
import json
import re
import unicodedata
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent

EVIDENCE_FILE = ROOT / "evaluation" / "evidence_candidates.json"
ARTICLES_FILE = ROOT / "data" / "processed" / "articles_clean.jsonl"

OUTPUT_FILE = ROOT / "evaluation" / "recovered_evidence.json"
REPORT_FILE = ROOT / "evaluation" / "evidence_recovery_report.txt"


GREEK_MAP = {
    "α": "alpha",
    "β": "beta",
    "γ": "gamma",
    "δ": "delta",
    "κ": "kappa",
    "μ": "mu",
    "π": "pi",
    "ω": "omega",
}


def load_jsonl(path):
    records = []

    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                records.append(json.loads(line))

    return records


def normalize_with_map(text):
    """
    Normalize text while preserving the original character
    position corresponding to every normalized character.
    """

    output = []
    position_map = []

    for index, character in enumerate(text):
        character = unicodedata.normalize("NFKC", character).lower()

        replacement = GREEK_MAP.get(character, character)

        for char in replacement:
            if char.isalnum():
                output.append(char)
                position_map.append(index)
            else:
                output.append(" ")
                position_map.append(index)

    # Collapse consecutive whitespace while retaining positions.
    normalized = []
    mapped_positions = []

    for char, original_position in zip(output, position_map):
        if char.isspace():
            if not normalized or normalized[-1] == " ":
                continue

            normalized.append(" ")
            mapped_positions.append(original_position)

        else:
            normalized.append(char)
            mapped_positions.append(original_position)

    return "".join(normalized).strip(), mapped_positions


def recover_sentence(evidence, body):
    original_evidence = evidence.get("evidence_sentence", "").strip()

    if not original_evidence or not body:
        return None, "NOT_FOUND_IN_ARTICLE"

    normalized_evidence, _ = normalize_with_map(original_evidence)
    normalized_body, position_map = normalize_with_map(body)

    if not normalized_evidence:
        return None, "NOT_FOUND_IN_ARTICLE"

    match_position = normalized_body.find(normalized_evidence)

    if match_position == -1:
        return None, "NOT_FOUND_IN_ARTICLE"

    match_end = match_position + len(normalized_evidence) - 1

    original_start = position_map[match_position]
    original_end = position_map[match_end] + 1

    # Find the preceding sentence boundary.
    start = original_start

    while start > 0 and body[start - 1] not in ".!?":
        start -= 1

    # Find the following sentence boundary.
    end = original_end

    while end < len(body):
        if body[end] in ".!?":
            end += 1
            break

        end += 1

    recovered = body[start:end].strip()

    # Avoid returning an excessively long passage.
    if len(recovered.split()) > 100:
        recovered = body[original_start:original_end].strip()
        return recovered, "MATCHED_TEXT_ONLY"

    if recovered:
        return recovered, "RECOVERED_FROM_ARTICLE"

    return None, "NOT_FOUND_IN_ARTICLE"


def main():
    evidence_records = json.loads(
        EVIDENCE_FILE.read_text(encoding="utf-8")
    )

    articles = load_jsonl(ARTICLES_FILE)

    article_map = {
        article["pmcid"]: article
        for article in articles
    }

    results = []

    for item in evidence_records:
        result = item.copy()

        # Preserve the original evidence for comparison.
        result["original_evidence_sentence"] = item.get(
            "evidence_sentence", ""
        )

        result["recovered_sentence"] = item.get(
            "evidence_sentence", ""
        )

        article = article_map.get(item.get("pmcid"))

        if article is None:
            result["recovery_status"] = "ARTICLE_NOT_FOUND"

        else:
            recovered, status = recover_sentence(
                item,
                article.get("body", "")
            )

            result["recovery_status"] = status

            if recovered:
                result["recovered_sentence"] = recovered

        results.append(result)

    OUTPUT_FILE.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    counts = Counter(
        item["recovery_status"] for item in results
    )

    report = [
        "EVIDENCE CONTEXT RECOVERY REPORT",
        "=" * 45,
        f"Total evidence records: {len(results)}",
        ""
    ]

    for status, count in sorted(counts.items()):
        report.append(f"{status}: {count}")

    report.extend([
        "",
        "NOTES:",
        "1. Matching uses normalized text.",
        "2. Recovered wording comes from the original cleaned article.",
        "3. MATCHED_TEXT_ONLY means sentence boundaries could not be safely recovered.",
        "4. Unmatched records are retained for further investigation.",
        "5. Recovery does not establish scientific relevance or evidence quality."
    ])

    REPORT_FILE.write_text(
        "\n".join(report),
        encoding="utf-8"
    )

    print("\n".join(report))
    print("\nOutput:", OUTPUT_FILE)
    print("Report:", REPORT_FILE)


if __name__ == "__main__":
    main()
