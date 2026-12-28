
import json
from pathlib import Path

path = Path("evaluation/pilot_questions.json")

with path.open("r", encoding="utf-8") as f:
    questions = json.load(f)

new_question = {
    "question_id": "Q028",
    "question": "How did the combination of moderate or severe obesity and cognitive decline affect CKD progression risk in patients with type 2 diabetes?",
    "expected_answer_concepts": [
        "Patients with both moderate or severe obesity and cognitive decline had 2.04 times higher CKD progression risk",
        "The comparison group had normal weight and an MMSE score of at least 24",
        "The association remained after adjustment for confounding factors",
        "The findings suggest a possible synergistic interaction",
        "The study was observational and further prospective studies are needed"
    ],
    "relevant_chunk_ids": [
        "PMC9553862_chunk_0034",
        "PMC9553862_chunk_0036"
    ],
    "difficulty": "hard"
}

existing_ids = {q["question_id"] for q in questions}

if new_question["question_id"] not in existing_ids:
    questions.append(new_question)
    print("Added Q028")
else:
    print("Q028 already exists")

with path.open("w", encoding="utf-8") as f:
    json.dump(questions, f, indent=2, ensure_ascii=False)

print("Total questions:", len(questions))
