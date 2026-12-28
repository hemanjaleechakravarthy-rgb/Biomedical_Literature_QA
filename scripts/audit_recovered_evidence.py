
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

INPUT = ROOT / "evaluation" / "recovered_evidence.json"
OUTPUT = ROOT / "evaluation" / "recovered_evidence_audit.json"
REPORT = ROOT / "evaluation" / "recovered_evidence_audit.txt"

records = json.loads(INPUT.read_text(encoding="utf-8"))

incomplete_starts = {
    "and", "but", "or", "because", "which", "that",
    "while", "whereas", "although", "including",
    "such", "these", "those", "lucidum", "respectively"
}

audited = []

for item in records:
    result = item.copy()
    sentence = result.get("recovered_sentence", "").strip()

    words = re.findall(r"[A-Za-z]+", sentence.lower())
    flags = []

    if not sentence:
        flags.append("EMPTY_RECOVERED_TEXT")

    if words and words[0] in incomplete_starts:
        flags.append("POSSIBLE_INCOMPLETE_OPENING")

    if sentence and sentence[0].islower():
        flags.append("LOWERCASE_OPENING")

    if sentence and not re.search(r"[.!?][\"')\]]?$", sentence):
        flags.append("MISSING_TERMINAL_PUNCTUATION")

    if len(words) < 8:
        flags.append("VERY_SHORT_PASSAGE")

    if len(words) > 75:
        flags.append("LONG_PASSAGE_REVIEW")

    result["audit_flags"] = flags
    result["audit_status"] = (
        "FLAG_FOR_REVIEW" if flags else "PASS_INITIAL_AUDIT"
    )

    audited.append(result)

OUTPUT.write_text(
    json.dumps(audited, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

counts = Counter(x["audit_status"] for x in audited)
flag_counts = Counter(
    flag
    for item in audited
    for flag in item["audit_flags"]
)

report = [
    "RECOVERED EVIDENCE AUDIT",
    "=" * 45,
    f"Total records: {len(audited)}",
    ""
]

for status, count in sorted(counts.items()):
    report.append(f"{status}: {count}")

report.append("\nAUDIT FLAGS:")

for flag, count in sorted(flag_counts.items()):
    report.append(f"{flag}: {count}")

report.extend([
    "",
    "NOTE:",
    "This is an automated preliminary audit.",
    "Flags require review and do not automatically mean rejection."
])

REPORT.write_text("\n".join(report), encoding="utf-8")

print("\n".join(report))
print("\nOutput:", OUTPUT)
print("Report:", REPORT)
