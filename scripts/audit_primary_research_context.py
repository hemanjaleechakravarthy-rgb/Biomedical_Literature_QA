
import json
import re
import csv
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent

EVIDENCE_FILE = ROOT / "evaluation" / "scientific_evidence_review.json"
ARTICLES_FILE = ROOT / "data" / "processed" / "articles_clean.jsonl"

OUTPUT_JSON = ROOT / "evaluation" / "primary_research_context_audit.json"
OUTPUT_CSV = ROOT / "evaluation" / "primary_research_context_audit.csv"

# Citation patterns such as [14], [14, 15], (14), and (14, 15).
CITATION_PATTERN = re.compile(
    r"\[\s*\d+(?:\s*[,–-]\s*\d+)*\s*\]"
    r"|\(\s*\d+(?:\s*[,–-]\s*\d+)*\s*\)"
)

def load_articles():
    articles = {}
    with ARTICLES_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                article = json.loads(line)
                articles[article["pmcid"]] = article
    return articles

def find_context(body, evidence, window=450):
    position = body.lower().find(evidence.lower())

    if position == -1:
        return None

    start = max(0, position - window)
    end = min(len(body), position + len(evidence) + window)

    return body[start:end]

def main():
    evidence_records = json.loads(
        EVIDENCE_FILE.read_text(encoding="utf-8")
    )

    articles = load_articles()

    pending = [
        x for x in evidence_records
        if x.get("scientific_review_status") == "PENDING_SCIENTIFIC_REVIEW"
        and x.get("article_type") == "research-article"
    ]

    results = []

    for item in pending:
        article = articles.get(item.get("pmcid"))

        if not article:
            results.append({
                "evidence_id": item.get("evidence_id"),
                "pmcid": item.get("pmcid"),
                "topic": item.get("topic"),
                "audit_status": "ARTICLE_NOT_FOUND"
            })
            continue

        body = article.get("body", "")
        evidence = item.get("recovered_sentence") or item.get(
            "evidence_sentence", ""
        )

        context = find_context(body, evidence)

        if context is None:
            status = "EVIDENCE_NOT_FOUND_IN_BODY"
            citations = []
        else:
            citations = CITATION_PATTERN.findall(evidence)

            if citations:
                status = "CITATION_MARKERS_PRESENT"
            else:
                status = "NO_INLINE_CITATION_MARKER"

        results.append({
            "evidence_id": item.get("evidence_id"),
            "pmcid": item.get("pmcid"),
            "topic": item.get("topic"),
            "article_title": article.get("title", ""),
            "evidence_sentence": evidence,
            "audit_status": status,
            "citation_markers": "; ".join(citations),
            "article_context": context or ""
        })

    OUTPUT_JSON.write_text(
        json.dumps(results, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        fields = [
            "evidence_id", "pmcid", "topic", "article_title",
            "evidence_sentence", "audit_status",
            "citation_markers", "article_context"
        ]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(results)

    print("=" * 65)
    print("PRIMARY RESEARCH CONTEXT AUDIT")
    print("=" * 65)
    print("Records inspected:", len(results))
    print("\nAudit status:")
    for status, count in Counter(
        x["audit_status"] for x in results
    ).items():
        print(f"{status}: {count}")

    print("\nJSON:", OUTPUT_JSON)
    print("CSV:", OUTPUT_CSV)
    print("\nRESULT: AUDIT COMPLETED")

if __name__ == "__main__":
    main()
