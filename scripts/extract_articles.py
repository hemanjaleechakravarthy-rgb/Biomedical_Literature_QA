
from pathlib import Path
import xml.etree.ElementTree as ET
import json
import re

ROOT = Path(__file__).resolve().parent.parent
XML_DIR = ROOT / "data" / "raw" / "xml"
OUTPUT_DIR = ROOT / "data" / "processed"
OUTPUT_FILE = OUTPUT_DIR / "articles.jsonl"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def clean_text(text):
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def get_text(element):
    return clean_text(" ".join(element.itertext()))


def find_element(parent, name):
    return next(
        (element for element in parent.iter()
         if element.tag.split("}")[-1] == name),
        None
    )


articles = []
failed = []

xml_files = sorted(XML_DIR.glob("*.xml"))

for xml_file in xml_files:
    try:
        root = ET.parse(xml_file).getroot()

        article = find_element(root, "article")
        if article is None:
            failed.append(xml_file.name)
            continue

        front = find_element(article, "front")
        body = find_element(article, "body")

        if body is None:
            failed.append(xml_file.name)
            continue

        title_element = (
            find_element(front, "article-title")
            if front is not None else None
        )

        abstract_element = (
            find_element(front, "abstract")
            if front is not None else None
        )

        title = get_text(title_element) if title_element is not None else ""
        abstract = get_text(abstract_element) if abstract_element is not None else ""
        body_text = get_text(body)

        if not title or not body_text:
            failed.append(xml_file.name)
            continue

        articles.append({
            "pmcid": xml_file.stem,
            "title": title,
            "abstract": abstract,
            "body": body_text
        })

    except Exception:
        failed.append(xml_file.name)

with OUTPUT_FILE.open("w", encoding="utf-8") as file:
    for article in articles:
        file.write(json.dumps(article, ensure_ascii=False) + "\n")

print("\nARTICLE EXTRACTION SUMMARY")
print("XML files found:", len(xml_files))
print("Articles extracted:", len(articles))
print("Failed files:", len(failed))
print("Output file:", OUTPUT_FILE)

if failed:
    print("Failed filenames:", failed[:20])
