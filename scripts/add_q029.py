
import json
from pathlib import Path

path = Path("evaluation/pilot_questions.json")

with path.open("r", encoding="utf-8") as f:
    questions = json.load(f)

new_question = {
    "question_id": "Q029",
    "question": "What individual associations did moderate or severe obesity and cognitive decline show with CKD progression risk in patients with type 2 diabetes?",
    "expected_answer_concepts": [
        "Moderate or severe obesity was associated with a 1.34-times risk of CKD progression",
        "Cognitive decline was also associated with a 1.34-times risk",
        "The comparison group had normal weight and an MMSE score of at least 24",
        "These findings describe associations and do not establish causation"
    ],
    "relevant_chunk_ids": [
        "PMC9553862_chunk_0035"
    ],
    "difficulty": "medium"
}

existing_ids = {q["question_id"] for q in questions}

if new_question["question_id"] not in existing_ids:
    questions.append(new_question)
    print("Added Q029")
else:
    print("Q029 already exists")

with path.open("w", encoding="utf-8") as f:
    json.dump(questions, f, indent=2, ensure_ascii=False)

print("Total questions:", len(questions))
