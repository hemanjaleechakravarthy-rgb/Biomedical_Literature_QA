
import csv
import time
import requests
import xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]

INPUT = ROOT / "data/raw/metadata/t2dm_retraction_audit.csv"
OUTPUT = ROOT / "data/raw/metadata/t2dm_retraction_relationships.csv"

URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

# Map each relationship to its correct reciprocal relationship.
REVERSE_RELATIONSHIPS = {
    "RetractionOf": "RetractionIn",
    "RetractionIn": "RetractionOf",
    "ExpressionOfConcernIn": "ExpressionOfConcernFor",
    "ExpressionOfConcernFor": "ExpressionOfConcernIn",
}

with open(INPUT, encoding="utf-8-sig", newline="") as f:
    records = list(csv.DictReader(f))

# Collect linked PubMed IDs.
linked_ids = set()

for row in records:
    for pmid in row["linked_pmids"].split(";"):
        pmid = pmid.strip()
        if pmid:
            linked_ids.add(pmid)

print("Unique linked PubMed IDs:", len(linked_ids))

# Retrieve structured metadata for linked records.
linked_records = {}

for pmid in sorted(linked_ids):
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

        if article is not None:
            types = [
                x.text or ""
                for x in article.findall(
                    ".//PublicationTypeList/PublicationType"
                )
            ]

            relationships = []

            for item in article.findall(
                ".//CommentsCorrectionsList/CommentsCorrections"
            ):
                relationships.append((
                    item.attrib.get("RefType", ""),
                    item.findtext("PMID", default=""),
                ))

            linked_records[pmid] = {
                "types": types,
                "relationships": relationships,
            }

    except Exception as error:
        print("Fetch error:", pmid, error)

    time.sleep(0.4)

# Verify each relationship independently.
results = []

for row in records:
    source_pmid = row["pmid"]

    source_links = [
        x.strip()
        for x in row["pubmed_correction_links"].split(";")
        if x.strip()
    ]

    linked_pmids = [
        x.strip()
        for x in row["linked_pmids"].split(";")
        if x.strip()
    ]

    # The relationship types and linked PMIDs are stored
    # in corresponding positions in the audit CSV.
    if len(source_links) != len(linked_pmids):
        print(
            "WARNING: Relationship/PMID count mismatch:",
            source_pmid,
            len(source_links),
            len(linked_pmids),
        )

    for source_ref_type, linked_pmid in zip(
        source_links, linked_pmids
    ):
        expected_reverse = REVERSE_RELATIONSHIPS.get(
            source_ref_type,
            "UNKNOWN_RELATIONSHIP",
        )

        target = linked_records.get(linked_pmid)

        if target is None:
            reciprocal = "LINKED_RECORD_NOT_FOUND"
            target_types = ""
        else:
            target_types = "; ".join(target["types"])

            reciprocal_found = any(
                ref_type == expected_reverse
                and ref_pmid == source_pmid
                for ref_type, ref_pmid in target["relationships"]
            )

            reciprocal = (
                "RECIPROCAL_LINK_CONFIRMED"
                if reciprocal_found
                else "RECIPROCAL_LINK_NOT_FOUND"
            )

        if source_ref_type == "RetractionOf":
            role = "RETRACTION_NOTICE"
        elif source_ref_type == "RetractionIn":
            role = "RETRACTED_ARTICLE"
        elif source_ref_type in (
            "ExpressionOfConcernIn",
            "ExpressionOfConcernFor",
        ):
            role = "EXPRESSION_OF_CONCERN"
        else:
            role = "OTHER_CORRECTION_RELATIONSHIP"

        results.append({
            "source_pmid": source_pmid,
            "source_pmcid": row["pmcid"],
            "source_role": role,
            "source_relationship": source_ref_type,
            "linked_pmid": linked_pmid,
            "linked_publication_types": target_types,
            "expected_reverse_relationship": expected_reverse,
            "reciprocal_status": reciprocal,
        })

fields = [
    "source_pmid",
    "source_pmcid",
    "source_role",
    "source_relationship",
    "linked_pmid",
    "linked_publication_types",
    "expected_reverse_relationship",
    "reciprocal_status",
]

with open(OUTPUT, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(results)

print("\nRelationships checked:", len(results))
print("Results:")

for status, count in Counter(
    x["reciprocal_status"] for x in results
).items():
    print(status, ":", count)

print("\nSaved:", OUTPUT)
