
import csv
import time
import requests
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

INPUT_FILE = ROOT / "data/raw/metadata/t2dm_screening.csv"
OUTPUT_FILE = ROOT / "data/raw/metadata/t2dm_retraction_audit.csv"

URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

with open(INPUT_FILE, encoding="utf-8-sig", newline="") as f:
    reader = csv.DictReader(f)
    flagged = [
        row for row in reader
        if row["screening_status"] == "EXCLUDE_RETRACTION_REVIEW"
    ]

results = []

for row in flagged:
    pmid = row["pmid"]

    result = {
        "pmcid": row["pmcid"],
        "pmid": pmid,
        "title": row["title"],
        "pubmed_publication_types": "",
        "pubmed_correction_links": "",
        "linked_pmids": "",
        "verification_status": "MANUAL_REVIEW_REQUIRED",
    }

    try:
        response = requests.get(
            URL,
            params={
                "db": "pubmed",
                "id": pmid,
                "retmode": "xml",
            },
            timeout=30,
        )
        response.raise_for_status()

        root = ET.fromstring(response.content)
        article = root.find(".//PubmedArticle")

        if article is None:
            result["verification_status"] = "PUBMED_RECORD_NOT_FOUND"
        else:
            publication_types = [
                item.text or ""
                for item in article.findall(
                    ".//PublicationTypeList/PublicationType"
                )
            ]

            correction_links = []
            linked_pmids = []

            for item in article.findall(
                ".//CommentsCorrectionsList/CommentsCorrections"
            ):
                ref_type = item.attrib.get("RefType", "")
                linked_pmid = item.findtext("PMID", default="")

                correction_links.append(ref_type)

                if linked_pmid:
                    linked_pmids.append(linked_pmid)

            result["pubmed_publication_types"] = "; ".join(
                publication_types
            )
            result["pubmed_correction_links"] = "; ".join(
                correction_links
            )
            result["linked_pmids"] = "; ".join(linked_pmids)

            if any(
                "Retraction of Publication" in item
                for item in publication_types
            ):
                result["verification_status"] = "PUBMED_RETRACTION_NOTICE"

            elif "RetractionIn" in correction_links:
                result["verification_status"] = "LINKED_RETRACTION_FOUND"

            elif "RetractionOf" in correction_links:
                result["verification_status"] = "RETRACTION_NOTICE_LINKED"

            else:
                result["verification_status"] = (
                    "NO_PUBMED_RETRACTION_LINK_FOUND"
                )

    except Exception as error:
        result["verification_status"] = (
            "FETCH_OR_PARSE_ERROR: " + str(error)
        )

    results.append(result)
    print(pmid, "|", result["verification_status"])

    time.sleep(0.4)

fieldnames = [
    "pmcid",
    "pmid",
    "title",
    "pubmed_publication_types",
    "pubmed_correction_links",
    "linked_pmids",
    "verification_status",
]

with open(OUTPUT_FILE, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(results)

print("\nTotal records checked:", len(results))
print("Audit saved to:", OUTPUT_FILE)
