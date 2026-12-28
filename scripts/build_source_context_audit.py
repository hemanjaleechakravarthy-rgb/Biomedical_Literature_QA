import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

MASTER = ROOT / "evaluation" / "scientific_evidence_review.json"
ARTICLES = ROOT / "data" / "processed" / "articles_clean.jsonl"
OUTPUT = ROOT / "evaluation" / "source_context_audit.json"

master = json.loads(MASTER.read_text(encoding="utf-8"))

articles = [
    json.loads(line)
    for line in ARTICLES.read_text(encoding="utf-8").splitlines()
    if line.strip()
]

article_map = {a["pmcid"]: a for a in articles}

pending = [
    r for r in master
    if r.get("scientific_review_status") == "PENDING_SCIENTIFIC_REVIEW"
    and r.get("source_context_verified") is not True
]

report = []

for record in pending:
    article = article_map.get(record["pmcid"])

    if not article:
        report.append({
            "evidence_id": record["evidence_id"],
            "pmcid": record["pmcid"],
            "source_match": False,
            "reason": "ARTICLE_NOT_FOUND"
        })
        continue

    body = article.get("body", "")
    target = re.findall(
        r"\w+",
        record.get("recovered_sentence", "").casefold()
    )

    matches = list(re.finditer(r"\w+", body))
    found = None

    if target:
        for i in range(len(matches) - len(target) + 1):
            source_words = [
                x.group().casefold()
                for x in matches[i:i + len(target)]
            ]

            if source_words == target:
                found = (
                    matches[i].start(),
                    matches[i + len(target) - 1].end()
                )
                break

    item = {
        "evidence_id": record["evidence_id"],
        "pmcid": record["pmcid"],
        "title": record.get("title"),
        "topic": record.get("topic"),
        "article_type": record.get("article_type"),
        "recovered_sentence": record.get("recovered_sentence"),
        "source_match": found is not None
    }

    if found:
        start, end = found
        item["source_start"] = start
        item["source_end"] = end
        item["source_context"] = body[
            max(0, start - 500):min(len(body), end + 500)
        ]
    else:
        item["reason"] = "RECOVERED_SENTENCE_NOT_FOUND"

    report.append(item)

OUTPUT.write_text(
    json.dumps(report, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

matched = sum(x["source_match"] for x in report)

print("SOURCE CONTEXT AUDIT")
print("=" * 50)
print("TOTAL RECORDS:", len(report))
print("SOURCE MATCHES:", matched)
print("NOT MATCHED:", len(report) - matched)
print("REPORT:", OUTPUT)
print("\nMASTER FILE MODIFIED: NO")