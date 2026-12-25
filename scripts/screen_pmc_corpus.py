
import csv
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
ID_FILE = ROOT / "data/raw/metadata/t2dm_title_all_ids.json"
OUTPUT = ROOT / "data/raw/metadata/t2dm_screening.csv"
CHECKPOINT = ROOT / "data/raw/metadata/t2dm_screening_checkpoint.json"
FAILED_FILE = ROOT / "data/raw/metadata/t2dm_failed_batches.json"

BATCH_SIZE = 50
TEST_LIMIT = None
PAUSE_SECONDS = 0.5
MAX_RETRIES = 3

FIELDS = [
    "pmcid", "pmid", "doi", "title", "article_type",
    "abstract", "license_url", "license_text",
    "is_retracted", "screening_status", "screening_note"
]

session = requests.Session()
session.headers.update({
    "User-Agent": "BiomedicalLiteratureQA/1.0 (academic research)"
})


def clean(element):
    if element is None:
        return ""
    return " ".join("".join(element.itertext()).split())


def article_value(article, pub_id_type):
    for item in article.findall(".//article-id"):
        if item.get("pub-id-type") == pub_id_type:
            return clean(item)
    return ""


def extract_article(article):
    pmcid = article_value(article, "pmcid")
    title = clean(article.find(".//article-title"))
    abstract = clean(article.find(".//abstract"))

    license_element = article.find(".//permissions/license")
    license_url = ""
    license_text = ""

    if license_element is not None:
       license_text = clean(license_element)

    # PMC stores licence URLs in the NISO ALI license_ref element.
    license_ref = article.find(
        ".//{http://www.niso.org/schemas/ali/1.0/}license_ref"
    )

    if license_ref is not None:
        license_url = clean(license_ref)

    # Fallback: check for a Creative Commons link.
    if not license_url:
        ext_link = license_element.find(".//ext-link")
        if ext_link is not None:
            license_url = ext_link.get(
                "{http://www.w3.org/1999/xlink}href", ""
            )

    article_type = article.get("article-type", "")
    pmid = article_value(article, "pmid")
    doi = article_value(article, "doi")

    # XML may not always expose retraction status.
    # Never assume that a missing notice means not retracted.
    retraction_text = clean(article.find(".//related-article")).lower()
    is_retracted = (
        "retract" in retraction_text
        or "retracted" in title.lower()
    )

    if is_retracted:
        status = "EXCLUDE_RETRACTION_REVIEW"
        note = "Retraction-related text detected; verify manually."
    elif not license_text:
        status = "PENDING_LICENSE"
        note = "No licence statement found in XML."
    elif not pmcid or not title:
        status = "PENDING_METADATA"
        note = "Required identifier or title missing."
    else:
        status = "PENDING_REVIEW"
        note = "Licence and relevance require verification."

    return {
        "pmcid": pmcid,
        "pmid": pmid,
        "doi": doi,
        "title": title,
        "article_type": article_type,
        "abstract": abstract,
        "license_url": license_url,
        "license_text": license_text,
        "is_retracted": str(is_retracted).lower(),
        "screening_status": status,
        "screening_note": note,
    }


def load_checkpoint():
    if CHECKPOINT.exists():
        return set(json.loads(CHECKPOINT.read_text(encoding="utf-8")))
    return set()


def save_checkpoint(done):
    CHECKPOINT.write_text(
        json.dumps(sorted(done)),
        encoding="utf-8"
    )



def main():
    if not ID_FILE.exists():
        raise FileNotFoundError(f"Candidate ID file not found: {ID_FILE}")

    data = json.loads(ID_FILE.read_text(encoding="utf-8"))
    ids = data["esearchresult"]["idlist"]

    if TEST_LIMIT is not None:
        ids = ids[:TEST_LIMIT]

    done = load_checkpoint()
    existing = set()

    if OUTPUT.exists():
        with OUTPUT.open("r", encoding="utf-8-sig", newline="") as f:
            existing = {
                row["pmcid"].replace("PMC", "")
                for row in csv.DictReader(f)
                if row.get("pmcid")
            }

    done.update(existing)

    failed_batches = []

    print("Candidate IDs:", len(ids))
    print("Already processed:", len(done))

    new_file = not OUTPUT.exists()

    with OUTPUT.open("a", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)

        if new_file:
            writer.writeheader()

        for start in range(0, len(ids), BATCH_SIZE):
            batch = [
                x for x in ids[start:start + BATCH_SIZE]
                if x not in done
            ]

            if not batch:
                continue

            url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

            try:
                response = None

                for attempt in range(1, MAX_RETRIES + 1):
                    try:
                        response = session.get(
                            url,
                            params={
                                "db": "pmc",
                                "id": ",".join(batch),
                                "retmode": "xml"
                            },
                            timeout=90
                        )
                        response.raise_for_status()
                        break

                    except requests.RequestException as error:
                        print(
                            f"Attempt {attempt}/{MAX_RETRIES} failed: {error}"
                        )

                        if attempt == MAX_RETRIES:
                            raise

                        time.sleep(attempt * 2)

                root = ET.fromstring(response.content)
                articles = root.findall(".//article")
                returned = set()

                for article in articles:
                    record = extract_article(article)

                    if not record["pmcid"]:
                        continue

                    numeric_id = record["pmcid"].replace("PMC", "")
                    returned.add(numeric_id)

                    if numeric_id not in done:
                        writer.writerow(record)
                        done.add(numeric_id)

                f.flush()
                save_checkpoint(done)

                missing = set(batch) - returned

                if missing:
                    failed_batches.append({
                        "batch_start": start,
                        "ids": sorted(missing),
                        "error": "IDs not returned by PMC EFetch"
                    })

                    FAILED_FILE.write_text(
                        json.dumps(failed_batches, indent=2),
                        encoding="utf-8"
                    )

                print(
                    f"Batch {start // BATCH_SIZE + 1}: "
                    f"{len(articles)} XML articles; "
                    f"{len(missing)} IDs not returned; "
                    f"{len(done)}/{len(ids)} processed"
                )

            except (requests.RequestException, ET.ParseError) as error:
                failed_batches.append({
                    "batch_start": start,
                    "ids": batch,
                    "error": str(error)
                })

                FAILED_FILE.write_text(
                    json.dumps(failed_batches, indent=2),
                    encoding="utf-8"
                )

                print("Batch error:", error)
                print("Failed batch saved for recovery.")

            time.sleep(PAUSE_SECONDS)

    save_checkpoint(done)

    print("\nScreening extraction finished.")
    print("CSV:", OUTPUT)
    print("Processed:", len(done))
    print("Candidate IDs:", len(ids))


if __name__ == "__main__":
    main()
