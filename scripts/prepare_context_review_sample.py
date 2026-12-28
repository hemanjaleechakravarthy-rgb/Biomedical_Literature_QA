import json
import random
from collections import defaultdict
from pathlib import Path

source = Path("evaluation/source_context_audit.json")
output = Path("evaluation/source_context_review_sample.json")

data = json.loads(source.read_text(encoding="utf-8"))

groups = defaultdict(list)

for record in data:
    if record.get("source_match"):
        key = (
            record.get("topic", "MISSING"),
            record.get("article_type", "MISSING")
        )
        groups[key].append(record)

rng = random.Random(42)
sample = []

for key in sorted(groups):
    records = groups[key][:]
    rng.shuffle(records)
    sample.append(records[0])

sample.sort(key=lambda x: (x["topic"], x["article_type"]))

output.write_text(
    json.dumps(sample, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

print("CONTEXT REVIEW SAMPLE")
print("=" * 45)
print("TOTAL SELECTED:", len(sample))
print("TOPIC-ARTICLE TYPE GROUPS:", len(groups))
print("SAMPLE FILE:", output)

print("\nSELECTED RECORDS:")
for record in sample:
    print(
        record["evidence_id"],
        "|",
        record["topic"],
        "|",
        record["article_type"]
    )

print("\nMASTER FILE MODIFIED: NO")