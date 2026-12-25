from pathlib import Path
import xml.etree.ElementTree as ET

xml_dir = Path("data/raw/xml")
files = list(xml_dir.glob("*.xml"))

valid = 0
invalid = []

for file in files:
    try:
        root = ET.parse(file).getroot()

        article = next(
            (x for x in root.iter()
             if x.tag.split("}")[-1] == "article"),
            None
        )

        has_body = (
            article is not None
            and any(
                x.tag.split("}")[-1] == "body"
                for x in article.iter()
            )
        )

        if has_body:
            valid += 1
        else:
            invalid.append(file.name)

    except Exception:
        invalid.append(file.name)

print("\nXML VALIDATION SUMMARY")
print("Total XML files:", len(files))
print("Valid full-text XML:", valid)
print("Invalid XML:", len(invalid))
print("Invalid files:", invalid[:20])