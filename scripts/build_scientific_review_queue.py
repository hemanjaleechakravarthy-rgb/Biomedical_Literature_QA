
import json
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

audit = json.loads(
    (ROOT / "evaluation/topic_relevance_audit.json").read_text(
        encoding="utf-8"
    )
)

master = json.loads(
    (ROOT / "evaluation/scientific_evidence_review.json").read_text(
        encoding="utf-8"
    )
)

master_by_id = {r["evidence_id"]: r for r in master}

if len(master_by_id) != len(master):
    raise ValueError("Duplicate evidence IDs in master file")

queue = []

TARGET_STATUSES = {
    "POSSIBLE_TOPIC_MISMATCH",
    "TOPIC_RELEVANCE_UNCLEAR"
}

for r in audit:
    m = master_by_id.get(r["evidence_id"])

    if m is None:
        raise ValueError(f"Missing master record: {r['evidence_id']}")

    if m.get("scientific_review_status") != "PENDING_SCIENTIFIC_REVIEW":
        continue

    if r.get("topic_audit_status") not in TARGET_STATUSES:
        continue

    queue.append({
        "evidence_id": r["evidence_id"],
        "pmcid": r["pmcid"],
        "title": r["title"],
        "assigned_topic": r["assigned_topic"],
        "topic_audit_status": r["topic_audit_status"],
        "source_context_verified": m.get("source_context_verified"),
        "evidence_sentence": r["evidence_sentence"],
        "review_decision": "",
        "review_reason": ""
    })

# Prioritize source-unverified records, then possible mismatches.
queue.sort(key=lambda r: (
    r["source_context_verified"] is True,
    0 if r["topic_audit_status"] == "POSSIBLE_TOPIC_MISMATCH" else 1,
    r["evidence_id"]
))

output = ROOT / "evaluation/scientific_review_queue.csv"

fields = [
    "evidence_id", "pmcid", "title", "assigned_topic",
    "topic_audit_status", "source_context_verified",
    "evidence_sentence", "review_decision", "review_reason"
]

with output.open("w", newline="", encoding="utf-8-sig") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(queue)

unverified = sum(
    r["source_context_verified"] is not True for r in queue
)

print("FOCUSED SCIENTIFIC REVIEW QUEUE")
print("=" * 45)
print("Pending questionable records:", len(queue))
print("Source verified:", len(queue) - unverified)
print("Source verification needed:", unverified)
print("Output:", output)

print(
    "VALIDATION:",
    "PASS" if len(queue) == 164 and unverified == 0 else "CHECK"
)
