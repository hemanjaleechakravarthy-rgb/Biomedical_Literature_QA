
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SOURCE = ROOT / "evaluation" / "recovered_evidence_audit.json"
OUTPUT = ROOT / "evaluation" / "flagged_evidence_decisions.json"

# Previously accepted for further scientific review.
KEEP = {
    "EV_0006", "EV_0021", "EV_0026", "EV_0029",
    "EV_0036", "EV_0061", "EV_0089", "EV_0111",
    "EV_0117", "EV_0148", "EV_0149", "EV_0154",
    "EV_0196", "EV_0209", "EV_0220", "EV_0231",
    "EV_0238", "EV_0239", "EV_0244", "EV_0256",
    "EV_0258", "EV_0299", "EV_0341", "EV_0349"
}

# Original context was inspected and the passage is recoverable.
CONTEXT_REPAIRED = {
    "EV_0004", "EV_0033", "EV_0038", "EV_0067",
    "EV_0068", "EV_0093", "EV_0151", "EV_0167",
    "EV_0280", "EV_0301", "EV_0356", "EV_0359",
    "EV_0368"
}
# Evidence cannot safely stand alone in its extracted form.
REJECT = {
    "EV_0115", "EV_0127", "EV_0177"
}

# Original passage not yet sufficiently verified.
HOLD = set()
records = json.loads(
    SOURCE.read_text(encoding="utf-8")
)

decisions = []

for item in records:
    evidence_id = item["evidence_id"]

    if evidence_id in KEEP:
        decision = "KEEP_FOR_SCIENTIFIC_REVIEW"
        reason = "Retained after preliminary manual review."

    elif evidence_id in CONTEXT_REPAIRED:
        decision = "KEEP_AFTER_CONTEXT_REVIEW"

        if evidence_id == "EV_0151":
          reason = "Original article passage verified; retain with source context."
        else:
         reason = "Original article context inspected; retain with source context."

    elif evidence_id in REJECT:
        decision = "REJECT_AS_STANDALONE"
        reason = "Extracted passage is incomplete or combines unsupported claims."

    elif evidence_id in HOLD:
        decision = "HOLD_FOR_SOURCE_VERIFICATION"
        reason = "Matching source passage has not yet been established."

    else:
        continue

    decisions.append({
        "evidence_id": evidence_id,
        "pmcid": item["pmcid"],
        "decision": decision,
        "reason": reason,
        "original_evidence": item["original_evidence_sentence"],
        "recovered_evidence": item["recovered_sentence"],
        "source_context_verified": evidence_id in CONTEXT_REPAIRED
    })

classified_ids = {x["evidence_id"] for x in decisions}

expected_ids = KEEP | CONTEXT_REPAIRED | REJECT | HOLD

if classified_ids != expected_ids:
    raise ValueError("Decision sets do not match the classified evidence IDs.")

if len(decisions) != 40:
    raise ValueError(
        f"Expected 40 decisions, but found {len(decisions)}."
    )

OUTPUT.write_text(
    json.dumps(decisions, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

from collections import Counter

counts = Counter(x["decision"] for x in decisions)

print("FLAGGED EVIDENCE DECISION REPORT")
print("=" * 45)
for decision, count in sorted(counts.items()):
    print(f"{decision}: {count}")

print("Total classified:", len(decisions))
print("Output:", OUTPUT)
