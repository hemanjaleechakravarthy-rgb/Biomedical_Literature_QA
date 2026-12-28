
"""
Biomedical Entity Extractor
Project: Biomedical Literature Question Answering

Purpose:
- Detect curated biomedical entities in evidence records.
- Normalize detected entities to canonical names.
- Preserve article, chunk, and evidence provenance.
- Preserve scientific review and evidence classifications.

Note:
This is dictionary-based entity recognition, not a
complete biomedical named-entity recognition system.
"""

import json
import re
from pathlib import Path

from src.knowledge_graph.entity_lexicon import ENTITY_LEXICON


ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT / "evaluation" / "scientific_evidence_review.json"
)

OUTPUT_DIR = ROOT / "data" / "knowledge_graph"

OUTPUT_FILE = OUTPUT_DIR / "detected_entities.json"

REPORT_FILE = (
    ROOT / "evaluation" / "entity_extraction_report.json"
)


def normalize_text(text):
    """Normalize text for case-insensitive matching."""
    text = str(text or "").lower()
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def alias_pattern(alias):
    """
    Create a case-insensitive pattern with word boundaries.

    Flexible whitespace supports variations such as
    'tumour necrosis factor-alpha'.
    """
    escaped = re.escape(normalize_text(alias))
    escaped = escaped.replace(r"\ ", r"\s+")

    return re.compile(
        r"(?<![a-z0-9])" + escaped + r"(?![a-z0-9])",
        flags=re.IGNORECASE,
    )


def load_evidence():
    """Load the scientific evidence review records."""
    with INPUT_FILE.open("r", encoding="utf-8") as file:
        records = json.load(file)

    if not isinstance(records, list):
        raise ValueError("Evidence input must be a JSON list.")

    return records


def extract_entities_from_record(record):
    """
    Detect entities in evidence text and verified source context.

    Each detection records where it was found.
    """
    evidence_text = record.get("evidence_sentence") or ""
    verified_context = record.get("verified_source_context") or ""

    original_context = record.get("original_evidence_sentence") or ""
    recovered_context = record.get("recovered_sentence") or ""

    text_sources = {
        "EVIDENCE_SENTENCE": evidence_text,
        "VERIFIED_SOURCE_CONTEXT": verified_context,
        "ORIGINAL_EVIDENCE_SENTENCE": original_context,
        "RECOVERED_SENTENCE": recovered_context,
    }

    detected = {}

    for entity in ENTITY_LEXICON:
        canonical_name = entity["name"]
        entity_type = entity["type"]

        for alias in entity["aliases"]:
            pattern = alias_pattern(alias)

            for source_name, source_text in text_sources.items():
                if not source_text:
                    continue

                for match in pattern.finditer(source_text):
                    key = (
                        canonical_name,
                        source_name,
                        match.start(),
                        match.end(),
                    )

                    detected[key] = {
                        "entity_name": canonical_name,
                        "entity_type": entity_type,
                        "matched_alias": match.group(0),
                        "matched_in": source_name,
                        "match_start": match.start(),
                        "match_end": match.end(),
                    }

    return list(detected.values())


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading scientific evidence records...")

    evidence_records = load_evidence()

    print("Evidence records:", len(evidence_records))

    extraction_results = []
    entity_frequency = {}
    entity_type_frequency = {}
    review_status_frequency = {}

    total_detections = 0
    records_with_entities = 0

    for record in evidence_records:
        detections = extract_entities_from_record(record)

        if detections:
            records_with_entities += 1

        total_detections += len(detections)

        review_status = (
            record.get("scientific_review_status") or "MISSING"
        )

        review_status_frequency[review_status] = (
            review_status_frequency.get(review_status, 0) + 1
        )

        for detection in detections:
            name = detection["entity_name"]
            entity_type = detection["entity_type"]

            entity_frequency[name] = (
                entity_frequency.get(name, 0) + 1
            )

            entity_type_frequency[entity_type] = (
                entity_type_frequency.get(entity_type, 0) + 1
            )

        extraction_results.append(
            {
                "evidence_id": record.get("evidence_id"),
                "pmcid": record.get("pmcid"),
                "chunk_id": record.get("chunk_id"),
                "topic": record.get("topic"),
                "scientific_review_status": review_status,
                "scientific_decision": record.get(
                    "scientific_decision"
                ),
                "scientific_classification": record.get(
                    "scientific_classification"
                ),
                "source_verification_status": record.get(
                    "source_verification_status"
                ),
                "detections": detections,
                "detected_entity_count": len(detections),
            }
        )

    # Save detailed entity detections.
    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            extraction_results,
            file,
            ensure_ascii=False,
            indent=2,
        )

    # Save an extraction summary.
    report = {
        "status": "SUCCESS",
        "input_evidence_records": len(evidence_records),
        "records_with_entities": records_with_entities,
        "records_without_entities": (
            len(evidence_records) - records_with_entities
        ),
        "total_entity_detections": total_detections,
        "unique_entities_detected": len(entity_frequency),
        "entity_frequency": dict(
            sorted(entity_frequency.items())
        ),
        "entity_type_frequency": dict(
            sorted(entity_type_frequency.items())
        ),
        "review_status_frequency": dict(
            sorted(review_status_frequency.items())
        ),
        "extraction_method": "CURATED_DICTIONARY_MATCHING",
        "biological_relationships_created": 0,
        "scientific_validation_claimed": False,
        "output_file": str(
            OUTPUT_FILE.relative_to(ROOT)
        ),
    }

    with REPORT_FILE.open("w", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)

    print("\n===== ENTITY EXTRACTION REPORT =====")
    print(json.dumps(report, indent=2))

    print("\nEntity extraction completed successfully!")


if __name__ == "__main__":
    main()
