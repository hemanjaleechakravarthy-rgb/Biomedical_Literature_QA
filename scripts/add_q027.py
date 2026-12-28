import json
from pathlib import Path

path = Path("evaluation/pilot_questions.json")

with path.open(encoding="utf-8") as f:
    questions = json.load(f)

if any(q["question_id"] == "Q027" for q in questions):
    print("Q027 already exists. No changes made.")
else:
    questions.append({
        "question_id": "Q027",
        "question": "In the study's comparison of patients with prediabetes and T2DM, what diagnostic performance did serum lncRNA RP4-605O3.4 show?",
        "expected_answer_concepts": [
            "Serum lncRNA RP4-605O3.4 was evaluated for distinguishing prediabetes from T2DM.",
            "Area under the ROC curve (AUC) was 0.957.",
            "The reported cutoff was less than or equal to 0.74.",
            "Sensitivity was 92.4%.",
            "Specificity was 98.0%.",
            "These are findings from the reported study and require further validation."
        ],
        "relevant_chunk_ids": [
            "PMC10200895_chunk_0032",
            "PMC10200895_chunk_0036"
        ],
        "difficulty": "medium"
    })

    with path.open("w", encoding="utf-8") as f:
        json.dump(questions, f, indent=2, ensure_ascii=False)

    print("Q027 added successfully.")
    print("Total questions:", len(questions))