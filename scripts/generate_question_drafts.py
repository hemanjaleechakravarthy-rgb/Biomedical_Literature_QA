
import json
import re
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "evaluation" / "question_candidate_pool.json"
OUTPUT_FILE = ROOT / "evaluation" / "evidence_candidates.json"
REPORT_FILE = ROOT / "evaluation" / "evidence_extraction_report.txt"

MIN_WORDS = 10
MAX_WORDS = 65

SCIENTIFIC_PATTERNS = [
    r"\b(increased|increases|increase|elevated|enhanced)\b",
    r"\b(decreased|decreases|decrease|reduced|reduces|reduction)\b",
    r"\b(improved|improves|improvement|restored|restores)\b",
    r"\b(associated with|correlated with|linked to|related to)\b",
    r"\b(significantly|significant|higher|lower)\b",
    r"\b(activates|activation|inhibits|inhibition|suppresses)\b",
    r"\b(induces|promotes|contributes to|leads to)\b",
    r"\b(plays a role|mediates|regulates|modulates)\b",
    r"\b(risk factor|odds ratio|hazard ratio|relative risk)\b",
    r"\b(expression|pathway|mechanism|insulin sensitivity)\b"
]

CAPTION_PATTERNS = [
    r"\bfigure\s*\d+",
    r"\bfig\.\s*\d+",
    r"\btable\s*\d+",
    r"\bsupplementary figure\b",
    r"\bsupplementary table\b",
    r"\bgraphical abstract\b"
]

def clean_sentence(sentence):
    sentence = re.sub(r"\s+", " ", sentence)
    return sentence.strip(" -:;,")

def split_sentences(text):
    text = re.sub(r"\[\s*\d+(?:\s*[-,]\s*\d+)*\s*\]", "", text)

    parts = re.split(r"(?<=[.!?])\s+", text)

    return [clean_sentence(x) for x in parts if clean_sentence(x)]

def scientific_score(sentence):
    text = sentence.lower()
    return sum(
        bool(re.search(pattern, text))
        for pattern in SCIENTIFIC_PATTERNS
    )

def is_caption(sentence):
    text = sentence.lower()
    return any(re.search(p, text) for p in CAPTION_PATTERNS)

def is_valid_evidence(sentence):
    words = sentence.split()

    if not MIN_WORDS <= len(words) <= MAX_WORDS:
        return False

    if is_caption(sentence):
        return False

    if scientific_score(sentence) < 1:
        return False

    if sentence.count("(") != sentence.count(")"):
        return False

    if sentence.lower().startswith((
        "figure", "fig.", "table", "copyright",
        "abbreviations", "keywords"
    )):
        return False

    return True

with INPUT_FILE.open("r", encoding="utf-8") as f:
    candidates = json.load(f)

evidence_records = []
seen = set()
stats = Counter()

for item in candidates:
    sentences = split_sentences(item["text"])

    for sentence in sentences:
        stats["sentences_examined"] += 1

        if not is_valid_evidence(sentence):
            stats["sentences_rejected"] += 1
            continue

        key = re.sub(r"[^a-z0-9]", "", sentence.lower())

        if key in seen:
            stats["duplicate_sentences"] += 1
            continue

        seen.add(key)

        evidence_records.append({
            "evidence_id": f"EV_{len(evidence_records) + 1:04d}",
            "topic": item["selected_topic"],
            "chunk_id": item["chunk_id"],
            "pmcid": item["pmcid"],
            "title": item["title"],
            "article_type": item["article_type"],
            "evidence_sentence": sentence,
            "scientific_pattern_score": scientific_score(sentence),
            "evidence_status": "REQUIRES_MANUAL_VERIFICATION",
            "proposed_question": "",
            "proposed_answer": ""
        })

        stats["evidence_extracted"] += 1

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

with OUTPUT_FILE.open("w", encoding="utf-8") as f:
    json.dump(evidence_records, f, indent=2, ensure_ascii=False)

topic_counts = Counter(x["topic"] for x in evidence_records)

report = [
    "SCIENTIFIC EVIDENCE EXTRACTION REPORT",
    "=" * 45,
    f"Input passages: {len(candidates)}",
    f"Sentences examined: {stats['sentences_examined']}",
    f"Evidence sentences extracted: {stats['evidence_extracted']}",
    f"Sentences rejected: {stats['sentences_rejected']}",
    f"Duplicate sentences: {stats['duplicate_sentences']}",
    "",
    "EVIDENCE BY TOPIC:"
]

for topic, count in sorted(topic_counts.items()):
    report.append(f"{topic}: {count}")

report.extend([
    "",
    "IMPORTANT:",
    "Extracted sentences are candidate evidence, not verified gold labels.",
    "Every sentence requires source and scientific-context verification."
])

REPORT_FILE.write_text("\n".join(report), encoding="utf-8")

print("\n".join(report))
print("\nEvidence file:", OUTPUT_FILE)
print("Report file:", REPORT_FILE)
