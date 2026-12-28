
import json
import random
from collections import defaultdict
from pathlib import Path

INPUT = Path("evaluation/generated_candidates.json")
OUTPUT = Path("evaluation/selected_candidates.json")

TARGET_PER_TOPIC = 25
RANDOM_SEED = 42

def main():
    with INPUT.open(encoding="utf-8") as f:
        candidates = json.load(f)

    grouped = defaultdict(list)

    for item in candidates:
        for topic in item["all_matching_topics"]:
            grouped[topic].append(item)

    random.seed(RANDOM_SEED)

    selected = []
    selected_ids = set()

    for topic in sorted(grouped):
        items = grouped[topic]
        random.shuffle(items)

        count = 0

        for item in items:
            chunk_id = item["chunk_id"]

            if chunk_id in selected_ids:
                continue

            selected.append({
                **item,
                "selected_topic": topic
            })

            selected_ids.add(chunk_id)
            count += 1

            if count >= TARGET_PER_TOPIC:
                break

        print(f"{topic}: selected {count}")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", encoding="utf-8") as f:
        json.dump(selected, f, indent=2, ensure_ascii=False)

    print("\nSELECTION SUMMARY")
    print("-----------------")
    print("Total selected passages:", len(selected))
    print("Unique chunks:", len(selected_ids))
    print("Output:", OUTPUT)
    print("Status: Candidate shortlist created; manual verification required.")

if __name__ == "__main__":
    main()
