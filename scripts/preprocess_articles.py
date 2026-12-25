
from pathlib import Path
import json
import re
import unicodedata
import statistics

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "data" / "processed" / "articles.jsonl"
OUTPUT_FILE = ROOT / "data" / "processed" / "articles_clean.jsonl"


def clean_text(text):
    if not isinstance(text, str):
        return ""

    # Normalize Unicode characters
    text = unicodedata.normalize("NFKC", text)

    # Remove unwanted control characters
    text = "".join(
        char for char in text
        if unicodedata.category(char) != "Cc" or char in "\n\t"
    )

    # Standardize whitespace
    text = re.sub(r"\s+", " ", text).strip()

    return text


processed = 0
failed = 0
word_counts = []
seen_pmcids = set()
duplicates = 0

with INPUT_FILE.open("r", encoding="utf-8") as source, \
     OUTPUT_FILE.open("w", encoding="utf-8") as destination:

    for line in source:
        try:
            article = json.loads(line)

            pmcid = article.get("pmcid", "")
            title = clean_text(article.get("title", ""))
            abstract = clean_text(article.get("abstract", ""))
            body = clean_text(article.get("body", ""))

            if not pmcid or not title or not body:
                failed += 1
                continue

            if pmcid in seen_pmcids:
                duplicates += 1
                continue

            seen_pmcids.add(pmcid)

            cleaned_article = {
                "pmcid": pmcid,
                "title": title,
                "abstract": abstract,
                "body": body
            }

            destination.write(
                json.dumps(cleaned_article, ensure_ascii=False) + "\n"
            )

            word_counts.append(len(body.split()))
            processed += 1

        except (json.JSONDecodeError, TypeError, AttributeError):
            failed += 1


print("\nPREPROCESSING SUMMARY")
print("Articles processed:", processed)
print("Failed records:", failed)
print("Duplicate PMCID records:", duplicates)

if word_counts:
    print("Average body words:", round(statistics.mean(word_counts)))
    print("Minimum body words:", min(word_counts))
    print("Maximum body words:", max(word_counts))

print("Output file:", OUTPUT_FILE)
