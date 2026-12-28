
import json

with open("evaluation/scientific_evidence_review.json", encoding="utf-8") as f:
    evidence_records = json.load(f)

with open("data/knowledge_graph/detected_entities.json", encoding="utf-8") as f:
    detected_records = json.load(f)

evidence = {r["evidence_id"]: r for r in evidence_records}

fields = {
    "EVIDENCE_SENTENCE": "evidence_sentence",
    "VERIFIED_SOURCE_CONTEXT": "verified_source_context",
    "ORIGINAL_EVIDENCE_SENTENCE": "original_evidence_sentence",
    "RECOVERED_SENTENCE": "recovered_sentence",
}

targets = {"ir", "cad", "dpn", "neuropathy"}
shown = {alias: 0 for alias in targets}

print("===== AMBIGUOUS ALIAS MATCH EXAMPLES =====")

for row in detected_records:
    record = evidence.get(row["evidence_id"], {})

    for detection in row["detections"]:
        alias = detection["matched_alias"].lower()

        if alias not in targets or shown[alias] >= 5:
            continue

        source_field = fields[detection["matched_in"]]
        sentence = record.get(source_field) or ""

        start = max(0, detection["match_start"] - 65)
        end = min(len(sentence), detection["match_end"] + 65)

        print("\nALIAS:", alias)
        print("ENTITY:", detection["entity_name"])
        print("SOURCE:", detection["matched_in"])
        print("EVIDENCE:", row["evidence_id"])
        print("REVIEW:", row["scientific_review_status"])
        print("CONTEXT:", sentence[start:end].replace("\n", " "))

        shown[alias] += 1

print("\n===== EXAMPLES SHOWN =====")
print(shown)
