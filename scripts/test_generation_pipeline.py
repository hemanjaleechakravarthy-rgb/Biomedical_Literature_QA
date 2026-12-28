
import sys
from pathlib import Path

# Add project root to Python path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.retrieval.reranker import BiomedicalReranker
from src.generation.answer_generator import BiomedicalAnswerGenerator


# Generation evaluation questions
questions = [
    "What causes beta-cell dysfunction in type 2 diabetes?",
    "How does insulin resistance contribute to type 2 diabetes?",
    "What role does inflammation play in type 2 diabetes?"
]


# Initialize retrieval and generation components
searcher = BiomedicalReranker()
generator = BiomedicalAnswerGenerator()


# Run generation tests
for number, question in enumerate(questions, start=1):

    print("\n" + "=" * 70)
    print(f"QUESTION {number}: {question}")

    # Retrieve and rerank evidence
    evidence = searcher.search(
        question,
        top_k=5,
        retrieval_k=20
    )

    # Generate answer
    result = generator.generate(question, evidence)

    # Display results
    print("\nGENERATION METHOD:", result["generation_method"])
    print("CITATIONS:", result["citations"])

    print("\nANSWER:")
    print(result["answer"])
