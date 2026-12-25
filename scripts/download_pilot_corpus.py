
import csv
import json
import time
import requests
import xml.etree.ElementTree as ET

from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/raw/metadata/t2dm_pilot_500_candidates.csv"
XML_DIR = ROOT / "data/raw/xml"
MANIFEST = ROOT / "data/raw/metadata/t2dm_download_manifest.csv"
FAILURES = ROOT / "data/raw/metadata/t2dm_download_failures.csv"

API_URL = "https://pmc.ncbi.nlm.nih.gov/api/oai/v1/mh/"

MAX_RETRIES = 5
PAUSE_SECONDS = 1.0

XML_DIR.mkdir(parents=True, exist_ok=True)

with open(INPUT, encoding="utf-8-sig", newline="") as f:
    records = list(csv.DictReader(f))

session = requests.Session()
session.headers.update({
    "User-Agent": "BiomedicalLiteratureQA/1.0"
})

manifest_fields = [
    "pmcid",
    "title",
    "xml_file",
    "download_status",
    "downloaded_at",
    "file_size_bytes",
]

failure_fields = [
    "pmcid",
    "title",
    "error",
]

manifest = []
failures = []

def valid_xml(path):
    try:
        root = ET.parse(path).getroot()

        article = next(
            (x for x in root.iter()
             if x.tag.split("}")[-1] == "article"),
            None
        )

        if article is None:
            return False

        return any(
            x.tag.split("}")[-1] == "body"
            for x in article.iter()
        )

    except (ET.ParseError, OSError):
        return False


def download_article(row):
    pmcid = row["pmcid"]
    numeric_id = pmcid.replace("PMC", "")
    output_file = XML_DIR / f"{pmcid}.xml"

    if output_file.exists() and valid_xml(output_file):
        return {
            "pmcid": pmcid,
            "title": row["title"],
            "xml_file": str(output_file.relative_to(ROOT)),
            "download_status": "ALREADY_DOWNLOADED",
            "downloaded_at": "",
            "file_size_bytes": output_file.stat().st_size,
        }

    params = {
        "verb": "GetRecord",
        "identifier": f"oai:pubmedcentral.nih.gov:{numeric_id}",
        "metadataPrefix": "pmc",
    }

    last_error = "Unknown error"

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = session.get(
                API_URL,
                params=params,
                timeout=60,
            )
            response.raise_for_status()

            root = ET.fromstring(response.content)

            oai_error = next(
                (x for x in root.iter()
                 if x.tag.split("}")[-1] == "error"),
                None
            )

            if oai_error is not None:
                raise ValueError(
                    f"OAI error: {oai_error.attrib} "
                    f"{oai_error.text or ''}"
                )

            article = next(
                (x for x in root.iter()
                 if x.tag.split("}")[-1] == "article"),
                None
            )

            if article is None:
                raise ValueError("Article element not found")

            has_body = any(
                x.tag.split("}")[-1] == "body"
                for x in article.iter()
            )

            if not has_body:
                raise ValueError("Full-text body not found")

            # Save the article itself, not the OAI wrapper.
            article_xml = ET.tostring(
                article,
                encoding="utf-8",
                xml_declaration=True,
            )

            temp_file = output_file.with_suffix(".tmp")
            temp_file.write_bytes(article_xml)
            temp_file.replace(output_file)

            return {
                "pmcid": pmcid,
                "title": row["title"],
                "xml_file": str(output_file.relative_to(ROOT)),
                "download_status": "DOWNLOADED",
                "downloaded_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "file_size_bytes": output_file.stat().st_size,
            }

        except Exception as error:
            last_error = str(error)
            print(
                f"Retry {attempt}/{MAX_RETRIES} "
                f"for {pmcid}: {last_error}"
            )

            if attempt < MAX_RETRIES:
                time.sleep(3 * attempt)

    failures.append({
        "pmcid": pmcid,
        "title": row["title"],
        "error": last_error,
    })

    return {
        "pmcid": pmcid,
        "title": row["title"],
        "xml_file": "",
        "download_status": "FAILED",
        "downloaded_at": "",
        "file_size_bytes": 0,
    }


def save_csv(path, fields, rows):
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


print("Total selected articles:", len(records))
print("Starting PMC XML downloads...\n")

for index, row in enumerate(records, start=1):
    result = download_article(row)
    manifest.append(result)

    status = result["download_status"]

    if status == "FAILED":
        print(f"[{index}/{len(records)}] FAILED: {row['pmcid']}")
    else:
        print(f"[{index}/{len(records)}] {status}: {row['pmcid']}")

    # Save progress so interrupted runs can be resumed.
    save_csv(MANIFEST, manifest_fields, manifest)
    save_csv(FAILURES, failure_fields, failures)

    time.sleep(PAUSE_SECONDS)

print("\nDOWNLOAD SUMMARY")
print("Total records:", len(records))
print("Downloaded:", sum(
    x["download_status"] == "DOWNLOADED"
    for x in manifest
))
print("Already downloaded:", sum(
    x["download_status"] == "ALREADY_DOWNLOADED"
    for x in manifest
))
print("Failed:", len(failures))
print("XML directory:", XML_DIR)
print("Manifest:", MANIFEST)
print("Failure log:", FAILURES)
