import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/raw/metadata/t2dm_screening.csv"
OUTPUT = ROOT / "data/raw/metadata/t2dm_license_audit.csv"

def classify(url):
    url = url.lower().strip()

    if "creativecommons.org/publicdomain/zero/1.0" in url:
        return "CC0_1.0", "CANDIDATE_APPROVE"

    if "creativecommons.org/licenses/by-nd/4.0" in url:
        return "CC_BY_ND_4.0", "HOLD_NO_DERIVATIVES_REVIEW"

    if "creativecommons.org/licenses/by/4.0" in url:
        return "CC_BY_4.0", "CANDIDATE_APPROVE"

    if "creativecommons.org/licenses/by/3.0" in url:
        return "CC_BY_3.0", "CANDIDATE_APPROVE"

    if "creativecommons.org/licenses/by/2.5" in url:
        return "CC_BY_2.5", "CANDIDATE_APPROVE"

    if "creativecommons.org/licenses/by/2.0" in url:
        return "CC_BY_2.0", "CANDIDATE_APPROVE"

    if "creativecommons.org/licenses/by/" in url:
        return "CC_BY_VERSION_UNCLEAR", "MANUAL_VERIFICATION"

    return "UNKNOWN", "MANUAL_VERIFICATION"


with INPUT.open("r", encoding="utf-8-sig", newline="") as f:
    records = list(csv.DictReader(f))

fields = [
    "pmcid",
    "title",
    "original_license_url",
    "normalized_license",
    "license_decision",
    "screening_status",
]

with OUTPUT.open("w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()

    for record in records:
        normalized, decision = classify(record["license_url"])

        writer.writerow({
            "pmcid": record["pmcid"],
            "title": record["title"],
            "original_license_url": record["license_url"],
            "normalized_license": normalized,
            "license_decision": decision,
            "screening_status": record["screening_status"],
        })

print("Licence audit completed.")
print("Total records:", len(records))
print("Output:", OUTPUT)