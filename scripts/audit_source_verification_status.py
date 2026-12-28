
import json
from collections import Counter, defaultdict

path = "evaluation/scientific_evidence_review.json"

with open(path, encoding="utf-8") as f:
    data = json.load(f)

records = data if isinstance(data, list) else next(
    (v for v in data.values() if isinstance(v, list)),
    []
)

statuses = Counter()
examples = defaultdict(list)

for record in records:
    status = record.get("source_verification_status", "MISSING")
    statuses[status] += 1

    if len(examples[status]) < 5:
        examples[status].append(record.get("evidence_id"))

print("SOURCE VERIFICATION STATUS DISTRIBUTION")
print("=" * 55)

for status, count in statuses.most_common():
    print(f"\n{status}: {count}")
    print("Examples:", examples[status])

print("\nEV_0167 CURRENT STATUS:")
for record in records:
    if record.get("evidence_id") == "EV_0167":
        print(record.get("source_verification_status"))
        break
