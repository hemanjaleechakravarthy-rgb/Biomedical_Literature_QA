import json
from pathlib import Path

path = Path("evaluation/pilot_questions.json")

with path.open(encoding="utf-8") as f:
    questions = json.load(f)

new_questions = [
    {
        "question_id": "Q023",
        "question": "How did ertugliflozin affect the progression of albuminuria in patients with type 2 diabetes?",
        "expected_answer_concepts": [
            "The study examined progression to microalbuminuria or macroalbuminuria",
            "Ertugliflozin reduced the rate of albuminuria progression compared with placebo",
            "Reported event rates were 94.8 versus 120.7 per 1000 person-years",
            "The hazard ratio was 0.79 with a 95% confidence interval of 0.72 to 0.86"
        ],
        "relevant_chunk_ids": [
            "PMC8099851_chunk_0028"
        ],
        "difficulty": "hard"
    },
    {
        "question_id": "Q024",
        "question": "What effect did ertugliflozin have on the regression of albuminuria in patients with type 2 diabetes?",
        "expected_answer_concepts": [
            "The study examined regression of microalbuminuria or macroalbuminuria",
            "Ertugliflozin increased the rate of albuminuria regression compared with placebo",
            "Reported event rates were 87.7 versus 72.3 per 1000 person-years",
            "The hazard ratio was 1.23 with a 95% confidence interval of 1.10 to 1.36",
            "Urinary albumin-to-creatinine ratio was reduced compared with placebo"
        ],
        "relevant_chunk_ids": [
            "PMC8099851_chunk_0029"
        ],
        "difficulty": "hard"
    },
    {
        "question_id": "Q025",
        "question": "In patients with type 2 diabetes and coronary artery disease, how did IL-6 and uric acid levels differ between the study's newly diagnosed and five-year groups?",
        "expected_answer_concepts": [
            "IL-6 levels were higher in the five-year group",
            "Uric acid levels were lower in the five-year group",
            "IL-6 showed a positive association with HbA1c",
            "Uric acid showed a negative association with IL-6 in the reported analysis",
            "The findings describe associations and do not establish causation"
        ],
        "relevant_chunk_ids": [
            "PMC10794757_chunk_0007",
            "PMC10794757_chunk_0008",
            "PMC10794757_chunk_0009",
            "PMC10794757_chunk_0012"
        ],
        "difficulty": "medium"
    },
    {
        "question_id": "Q026",
        "question": "What associations did the study report between PPARG genetic variants and periodontitis in people with type 2 diabetes?",
        "expected_answer_concepts": [
            "The PPARG rs1151999-GG genotype was associated with a lower chance of periodontitis in people with T2DM",
            "The CCGT haplotype was associated with an increased periodontitis-related disease phenotype",
            "The reported findings describe genetic associations rather than proof of causation"
        ],
        "relevant_chunk_ids": [
            "PMC10095581_chunk_0041"
        ],
        "difficulty": "hard"
    }
]

existing_ids = {q["question_id"] for q in questions}

for question in new_questions:
    if question["question_id"] not in existing_ids:
        questions.append(question)
        existing_ids.add(question["question_id"])
        print("Added:", question["question_id"])
    else:
        print("Already exists:", question["question_id"])

with path.open("w", encoding="utf-8") as f:
    json.dump(questions, f, indent=2, ensure_ascii=False)

print("\nTotal questions:", len(questions))