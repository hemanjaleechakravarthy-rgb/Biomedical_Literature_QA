
import json
import re
from pathlib import Path
from collections import Counter

METADATA = Path("data/vector_db/chunks_metadata.jsonl")
QUESTIONS = Path("evaluation/pilot_questions.json")
OUTPUT = Path("evaluation/generated_candidates.json")

# Topics to identify useful T2DM passages.
TOPICS = {
    "insulin_resistance": [
        "insulin resistance", "insulin sensitivity", "glucose uptake"
    ],
    "beta_cell_dysfunction": [
        "beta cell", "beta-cell", "insulin secretion"
    ],
    "oxidative_stress": [
        "oxidative stress", "reactive oxygen species", "ROS"
    ],
    "inflammation": [
        "inflammation", "inflammatory cytokines", "TNF-alpha", "IL-6"
    ],
    "diabetes_complications": [
        "diabetic nephropathy", "retinopathy", "neuropathy",
        "chronic kidney disease"
    ],
    "genetics_epigenetics": [
        "DNA methylation", "histone modification", "genetic variant",
        "microRNA"
    ],
    "treatment": [
        "metformin", "SGLT2", "GLP-1", "treatment", "therapy"
    ],
    "cardiovascular": [
        "cardiovascular disease", "coronary artery disease",
        "atherosclerosis"
    ]
}


def load_chunks():
    chunks = []
    with METADATA.open(encoding="utf-8") as file:
        for line in file:
            if line.strip():
                chunks.append(json.loads(line))
    return chunks


def main():
    chunks = load_chunks()

    with QUESTIONS.open(encoding="utf-8") as file:
        existing = json.load(file)

    used_chunks = {
        chunk_id
        for question in existing
        for chunk_id in question["relevant_chunk_ids"]
    }

    candidates = []
    topic_counts = Counter()

    for chunk in chunks:
        text = chunk.get("text", "").lower()
        if len(text.split()) < 50:
            continue

        matches = []

        for topic, keywords in TOPICS.items():
            if any(keyword.lower() in text for keyword in keywords):
                matches.append(topic)

        if not matches:
            continue

        # Prefer passages not already used in the gold pilot set.
        if chunk["chunk_id"] in used_chunks:
            continue

        for topic in matches:
            topic_counts[topic] += 1

        candidates.append({
            "topic": matches[0],
            "all_matching_topics": matches,
            "chunk_id": chunk["chunk_id"],
            "pmcid": chunk["pmcid"],
            "title": chunk["title"],
            "text": chunk["text"],
            "review_status": "PENDING_MANUAL_REVIEW"
        })

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", encoding="utf-8") as file:
        json.dump(candidates, file, indent=2, ensure_ascii=False)

    print("\nEVALUATION CANDIDATE GENERATION")
    print("--------------------------------")
    print("Existing curated questions:", len(existing))
    print("Corpus chunks examined:", len(chunks))
    print("Unused candidate passages:", len(candidates))
    print("\nTopic matches:")

    for topic, count in sorted(topic_counts.items()):
        print(f"{topic}: {count}")

    print("\nOutput:", OUTPUT)
    print("Status: Candidates generated; not yet gold evaluation questions.")


if __name__ == "__main__":
    main()
