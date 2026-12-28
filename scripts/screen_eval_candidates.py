
import json
import re
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / "evaluation" / "selected_candidates.json"
OUTPUT = ROOT / "evaluation" / "quality_screened_candidates.json"
REPORT = ROOT / "evaluation" / "candidate_screening_report.txt"
XML_DIR = ROOT / "data" / "raw" / "xml"

MIN_WORDS = 70

def get_article_type(pmcid):
    path = XML_DIR / f"{pmcid}.xml"

    if not path.exists():
        return "MISSING_XML"

    try:
        root = ET.parse(path).getroot()
        return root.attrib.get("article-type", "NOT_SPECIFIED")
    except ET.ParseError:
        return "INVALID_XML"

def screen(item):
    text = item.get("text", "").strip()
    words = re.findall(r"\b[\w-]+\b", text)
    lower = text.lower()

    reasons = []

    if len(words) < MIN_WORDS:
        reasons.append("TOO_SHORT")

    if re.search(r"\b(fig(?:ure)?\.?|table)\s*\d+", lower):
        reasons.append("FIGURE_OR_TABLE_REFERENCE")

    caption_terms = [
        "volcano plot",
        "heatmap",
        "error bars",
        "figure legend",
        "panel a shows",
        "panel b shows",
        "supplementary figure",
    ]

    caption_hits = sum(term in lower for term in caption_terms)

    if caption_hits >= 2:
        reasons.append("CAPTION_HEAVY")

    if len(words) > 0:
        unique_ratio = len(set(words)) / len(words)
        if unique_ratio < 0.25:
            reasons.append("LOW_WORD_DIVERSITY")

    article_type = get_article_type(item["pmcid"])

    if article_type in {"MISSING_XML", "INVALID_XML"}:
        reasons.append(article_type)

    result = dict(item)
    result["article_type"] = article_type
    result["word_count"] = len(words)
    result["screening_reasons"] = reasons
    result["review_status"] = (
        "PENDING_MANUAL_REVIEW" if not reasons
        else "FLAGGED_FOR_REVIEW"
    )

    return result

def main():
    candidates = json.loads(INPUT.read_text(encoding="utf-8"))

    screened = [screen(item) for item in candidates]

    passed = [
        item for item in screened
        if item["review_status"] == "PENDING_MANUAL_REVIEW"
    ]

    flagged = [
        item for item in screened
        if item["review_status"] == "FLAGGED_FOR_REVIEW"
    ]

    OUTPUT.write_text(
        json.dumps(screened, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    counts = Counter(
        reason
        for item in screened
        for reason in item["screening_reasons"]
    )

    types = Counter(item["article_type"] for item in screened)

    lines = [
        "EVALUATION CANDIDATE SCREENING REPORT",
        "=" * 45,
        f"Total candidates: {len(screened)}",
        f"Passed initial screening: {len(passed)}",
        f"Flagged for manual review: {len(flagged)}",
        "",
        "ARTICLE TYPES:",
    ]

    lines.extend(f"{key}: {value}" for key, value in types.items())

    lines.extend(["", "SCREENING FLAGS:"])
    lines.extend(
        f"{key}: {value}" for key, value in counts.most_common()
    )

    lines.extend(["", "FIRST 15 FLAGGED CANDIDATES:"])

    for item in flagged[:15]:
        lines.append(
            f"{item['chunk_id']} | "
            f"{item['screening_reasons']} | "
            f"{item['title']}"
        )

    REPORT.write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines))
    print(f"\nDetailed candidates: {OUTPUT}")
    print(f"Report: {REPORT}")

if __name__ == "__main__":
    main()
