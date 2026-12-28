import json
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent.parent

QUESTIONS_FILE = ROOT / "evaluation" / "pilot_questions.json"
CHUNKS_FILE = ROOT / "data" / "vector_db" / "chunks_metadata.jsonl"

with QUESTIONS_FILE.open("r", encoding="utf-8") as f:
    questions = json.load(f)

chunk_ids = set()

with CHUNKS_FILE.open("r", encoding="utf-8") as f:
    for line in f:
        chunk = json.loads(line)
        chunk_ids.add(chunk["chunk_id"])

errors = []
question_ids = set()

for item in questions:
    qid = item.get("question_id")

    if not qid or qid in question_ids:
        errors.append(f"Missing or duplicate question ID: {qid}")
    question_ids.add(qid)

    if not item.get("question"):
        errors.append(f"{qid}: Missing question")

    if not item.get("expected_answer_concepts"):
        errors.append(f"{qid}: Missing expected answer concepts")

    if not item.get("relevant_chunk_ids"):
        errors.append(f"{qid}: Missing relevant chunk IDs")

    for cid in item.get("relevant_chunk_ids", []):
        if cid not in chunk_ids:
            errors.append(f"{qid}: Chunk not found: {cid}")

question_texts = [
    item["question"].strip().lower()
    for item in questions
    if item.get("question")
]

duplicate_texts = [
    text for text, count in Counter(question_texts).items()
    if count > 1
]

print("Duplicate question texts:", len(duplicate_texts))

for text in duplicate_texts:
    print("DUPLICATE:", text)

print("\nDIFFICULTY DISTRIBUTION")
for difficulty, count in Counter(
    item.get("difficulty", "MISSING") for item in questions
).items():
    print(difficulty, ":", count)

print("\nEVALUATION DATASET VALIDATION")
print("=" * 45)
print("Total questions:", len(questions))
print("Unique question IDs:", len(question_ids))
print("Available corpus chunks:", len(chunk_ids))
print("Validation errors:", len(errors))

if errors:
    for error in errors:
        print("ERROR:", error)
else:
    print("RESULT: ALL CHECKS PASSED")