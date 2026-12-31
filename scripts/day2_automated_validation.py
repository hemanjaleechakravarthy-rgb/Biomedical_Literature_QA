
import json
import time
from pathlib import Path
from datetime import datetime

from src.retrieval.hybrid_search import HybridSearch
from src.generation.answer_generator import (
    BiomedicalAnswerGenerator,
    INSUFFICIENT_EVIDENCE
)

ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = ROOT / "evaluation"

QUESTIONS = [
    "What happens to pancreatic beta-cell function during the progression from insulin resistance to type 2 diabetes?",
    "What are the major mechanisms contributing to insulin resistance in type 2 diabetes?",
    "How does chronic inflammation contribute to type 2 diabetes?",
    "What role does the liver play in the development of type 2 diabetes?",
    "What biological mechanisms are associated with diabetic complications?"
]


def main():

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    report = {
        "timestamp": datetime.now().isoformat(),
        "project": "Biomedical Literature Question Answering",
        "tests": [],
        "summary": {}
    }

    print("=" * 65)
    print("DAY-2 AUTOMATED VALIDATION")
    print("=" * 65)

    print("\nInitializing hybrid retrieval...")
    retriever = HybridSearch()

    print("Initializing local answer generator...")
    generator = BiomedicalAnswerGenerator()

    total_latency = 0
    fallback_count = 0
    citation_pass_count = 0
    abstention_count = 0
    failure_count = 0
    retrieval_pass_count = 0
    successful_questions = 0

    for index, question in enumerate(QUESTIONS, start=1):

        print(f"\n[{index}/{len(QUESTIONS)}] {question}")

        test = {
            "question": question,
            "status": "FAILED"
        }

        try:

            start = time.perf_counter()

            evidence = retriever.search(
                question,
                top_k=5
            )

            retrieval_time = time.perf_counter() - start

            if evidence:
                retrieval_pass_count += 1

            generation_start = time.perf_counter()

            response = generator.generate(
                query=question,
                evidence=evidence
            )

            generation_time = time.perf_counter() - generation_start

            total_time = retrieval_time + generation_time
            total_latency += total_time

            answer = response["answer"]
            citations = response["citations"]
            method = response["generation_method"]

            available_sources = list(dict.fromkeys(
                item["pmcid"]
                for item in evidence
                if item.get("pmcid")
            ))

            # Check whether the generator correctly abstained.
            is_abstention = (
                answer.strip() == INSUFFICIENT_EVIDENCE
                and not citations
                and method == "EXTRACTIVE_FALLBACK"
            )

            # Validate citations against retrieved evidence.
            citation_valid = (
                bool(citations)
                and all(
                    citation in available_sources
                    for citation in citations
                )
                and all(
                    f"[{citation}]" in answer
                    for citation in citations
                )
            )

            if citation_valid:

                citation_pass_count += 1
                test_outcome = "PASS"

            elif is_abstention:

                abstention_count += 1
                test_outcome = "VALID_ABSTENTION"

            else:

                failure_count += 1
                test_outcome = "FAIL"

            if method == "EXTRACTIVE_FALLBACK":
                fallback_count += 1

            successful_questions += 1

            test.update({
                "status": "COMPLETED",
                "validation_outcome": test_outcome,
                "retrieved_chunks": len(evidence),
                "retrieved_sources": available_sources,
                "answer": answer,
                "citations": citations,
                "generation_method": method,
                "citation_validation": citation_valid,
                "retrieval_latency_seconds": round(
                    retrieval_time, 3
                ),
                "generation_latency_seconds": round(
                    generation_time, 3
                ),
                "total_latency_seconds": round(
                    total_time, 3
                )
            })

            print("Retrieved chunks:", len(evidence))
            print("Generation method:", method)
            print("Validation outcome:", test_outcome)
            print("Total latency:", round(total_time, 2), "seconds")

        except Exception as error:

            test["error"] = str(error)
            failure_count += 1

            print("TEST FAILED:", error)

        report["tests"].append(test)

    # Test whether the system abstains when no evidence is supplied.
    empty_answer, empty_citations = (
        BiomedicalAnswerGenerator.extractive_answer(
            [],
            "Explain type 2 diabetes."
        )
    )

    empty_evidence_pass = (
        empty_answer == INSUFFICIENT_EVIDENCE
        and empty_citations == []
    )

    report["empty_evidence_test"] = {
        "passed": empty_evidence_pass,
        "answer": empty_answer,
        "citations": empty_citations
    }

    report["summary"] = {
        "questions_total": len(QUESTIONS),
        "questions_completed": successful_questions,
        "retrieval_successes": retrieval_pass_count,
        "citation_validation_passes": citation_pass_count,
        "valid_abstentions": abstention_count,
        "validation_failures": failure_count,
        "extractive_fallback_count": fallback_count,
        "fallback_rate": round(
            fallback_count / successful_questions, 3
        ) if successful_questions else None,
        "average_total_latency_seconds": round(
            total_latency / successful_questions, 3
        ) if successful_questions else None,
        "empty_evidence_test_passed": empty_evidence_pass,
        "overall_execution_passed": (
            successful_questions == len(QUESTIONS)
            and retrieval_pass_count == len(QUESTIONS)
            and empty_evidence_pass
            and failure_count == 0
        )
    }

    json_path = REPORT_DIR / "day2_validation_report.json"
    summary_path = REPORT_DIR / "day2_validation_summary.txt"

    with open(json_path, "w", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    with open(summary_path, "w", encoding="utf-8") as file:

        file.write("DAY-2 AUTOMATED VALIDATION SUMMARY\n")
        file.write("=" * 45 + "\n\n")

        for key, value in report["summary"].items():
            file.write(f"{key}: {value}\n")

        file.write(
            f"\nEmpty evidence test: {empty_evidence_pass}\n"
        )

        file.write("\nIndividual question results:\n")

        for item in report["tests"]:

            file.write(
                f"\nQuestion: {item['question']}\n"
                f"Status: {item['status']}\n"
                f"Method: {item.get('generation_method', 'N/A')}\n"
                f"Outcome: {item.get('validation_outcome', 'N/A')}\n"
                f"Citation validation: "
                f"{item.get('citation_validation', 'N/A')}\n"
            )

    print("\n" + "=" * 65)
    print("VALIDATION COMPLETE")
    print("=" * 65)

    print(json.dumps(report["summary"], indent=4))

    print("\nReports saved:")
    print(json_path)
    print(summary_path)


if __name__ == "__main__":
    main()
