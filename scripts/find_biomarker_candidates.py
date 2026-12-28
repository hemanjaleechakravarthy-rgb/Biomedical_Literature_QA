import json

METADATA = "data/vector_db/chunks_metadata.jsonl"

terms = [
    "biomarker",
    "predictive value",
    "sensitivity",
    "specificity",
    "receiver operating",
    "diagnostic accuracy",
]

with open(METADATA, encoding="utf-8") as f:
    rows = [json.loads(line) for line in f]

found = 0

for row in rows:
    text = row["text"].lower()

    if row["pmcid"] == "PMC10636008":
        continue

    matches = sum(term in text for term in terms)

    if matches >= 2:
        print("\n" + "=" * 70)
        print("CHUNK:", row["chunk_id"])
        print("TITLE:", row["title"])
        print("MATCHES:", matches)
        print("PASSAGE:", row["text"][:1100])

        found += 1

        if found >= 12:
            break

print("\nTotal candidates displayed:", found)