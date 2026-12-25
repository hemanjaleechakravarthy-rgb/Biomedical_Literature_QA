
import csv
import random
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]

LICENSE_FILE = ROOT / "data/raw/metadata/t2dm_license_audit.csv"
SCREENING_FILE = ROOT / "data/raw/metadata/t2dm_screening.csv"
OUTPUT_FILE = ROOT / "data/raw/metadata/t2dm_pilot_500_candidates.csv"

TARGET_COUNT = 500
RANDOM_SEED = 42

ALLOWED_TYPES = {
    "research-article",
    "review-article",
    "systematic-review",
}

with open(LICENSE_FILE, encoding="utf-8-sig", newline="") as f:
    license_records = list(csv.DictReader(f))

with open(SCREENING_FILE, encoding="utf-8-sig", newline="") as f:
    screening_records = {
        row["pmcid"]: row
        for row in csv.DictReader(f)
    }

candidates = []

for license_row in license_records:
    pmcid = license_row["pmcid"]
    screening_row = screening_records.get(pmcid)

    if screening_row is None:
        continue

    if license_row["license_decision"] != "CANDIDATE_APPROVE":
        continue

    if screening_row["screening_status"] != "PENDING_REVIEW":
        continue

    if screening_row["article_type"] not in ALLOWED_TYPES:
        continue

    combined = dict(screening_row)
    combined["normalized_license"] = license_row["normalized_license"]
    combined["original_license_url"] = license_row["original_license_url"]

    candidates.append(combined)

# Stable, reproducible random selection.
candidates.sort(key=lambda x: x["pmcid"])

rng = random.Random(RANDOM_SEED)
rng.shuffle(candidates)

selected = candidates[:TARGET_COUNT]

if len(selected) < TARGET_COUNT:
    raise ValueError(
        f"Only {len(selected)} candidates available; "
        f"{TARGET_COUNT} required."
    )

fields = list(selected[0].keys())

with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(selected)

print("Eligible candidates:", len(candidates))
print("Selected pilot papers:", len(selected))
print("Random seed:", RANDOM_SEED)

print("\nSelected article types:")

for article_type, count in Counter(
    x["article_type"] for x in selected
).items():
    print(article_type, ":", count)

print("\nSelected licence families:")

for license_type, count in Counter(
    x["normalized_license"] for x in selected
).items():
    print(license_type, ":", count)

print("\nSaved:", OUTPUT_FILE)
