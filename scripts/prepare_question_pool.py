import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "evaluation" / "quality_screened_candidates.json"
OUTPUT_FILE = ROOT / "evaluation" / "question_candidate_pool.json"

with INPUT_FILE.open("r", encoding="utf-8") as f:
    candidates = json.load(f)

pool = []

for item in candidates:
    if item.get("review_status") == "PENDING_MANUAL_REVIEW":
        record = item.copy()
        record["candidate_status"] = "PENDING_GOLD_QA_CREATION"
        pool.append(record)

with OUTPUT_FILE.open("w", encoding="utf-8") as f:
    json.dump(pool, f, indent=2, ensure_ascii=False)

print("QUESTION CANDIDATE POOL")
print("=" * 40)
print("Source candidates:", len(candidates))
print("Candidates transferred:", len(pool))
print("Flagged candidates excluded:", len(candidates) - len(pool))
print("Gold QA cases created: 0")
print("Output:", OUTPUT_FILE)