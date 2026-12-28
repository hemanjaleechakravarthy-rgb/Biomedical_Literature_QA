
import sys
import json
import time
import re
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.retrieval.reranker import BiomedicalReranker
from src.generation.answer_generator import BiomedicalAnswerGenerator


QUESTIONS = [
    "What causes beta-cell dysfunction in type 2 diabetes?",
    "How does insulin resistance contribute to type 2 diabetes?",
    "What role does inflammation play in type 2 diabetes?"
]


def analyze_existing_report():

    report_path = ROOT / "evaluation" / "generation_pilot_results.json"

    if not report_path.exists():
        print("ERROR: Generation report not found.")
        return

    with report_path.open("r", encoding="utf-8") as file:
        data = json.load(file)

    records = data.get("records", [])
    total = len(records)
    fallback_count = 0
    total_latency = 0.0
    quality_records = []

    for record in records:

        answer = record.get("answer", "")
        citations = {
            str(c).upper() for c in record.get("citations", [])
        }
        sources = {
            str(s).upper() for s in record.get("retrieved_sources", [])
        }

        answer_citations = {
            c.upper() for c in re.findall(
                r"\[(PMC\d{7,9})\]", answer, re.IGNORECASE
            )
        }

        evidence_lines = [
            line for line in answer.splitlines()
            if re.search(r"\[PMC\d{7,9}\]", line, re.IGNORECASE)
        ]

        latency = record.get("latency_seconds")
        method = record.get("generation_method", "")

        checks = {
            "answer_present": bool(answer.strip()),
            "citation_present": bool(citations),
            "citations_match_retrieved_sources": (
                bool(citations) and citations.issubset(sources)
            ),
            "answer_citations_match_metadata": (
                bool(answer_citations) and answer_citations == citations
            ),
            "no_unsupported_citations": not record.get(
                "unsupported_citations", []
            ),
            "generation_method_recorded": bool(method),
            "latency_recorded": (
                isinstance(latency, (int, float)) and latency >= 0
            )
        }

        warnings = []

        if len(evidence_lines) < 2:
            warnings.append("FEW_EVIDENCE_SENTENCES")

        if method == "EXTRACTIVE_FALLBACK":
            fallback_count += 1

        if isinstance(latency, (int, float)):
            total_latency += latency

        quality_records.append({
            "question_id": record.get("question_id"),
            "checks": checks,
            "structural_checks_passed": all(checks.values()),
            "evidence_sentence_count": len(evidence_lines),
            "answer_word_count": record.get("answer_word_count"),
            "latency_seconds": latency,
            "generation_method": method,
            "warnings": warnings
        })

    summary = {
        "total_questions": total,
        "fallback_count": fallback_count,
        "fallback_rate_percent": round(
            fallback_count / total * 100, 2
        ) if total else 0,
        "average_latency_seconds": round(
            total_latency / total, 3
        ) if total else 0,
        "structural_checks_passed": sum(
            r["structural_checks_passed"] for r in quality_records
        ),
        "questions_with_warnings": sum(
            bool(r["warnings"]) for r in quality_records
        )
    }

    data["automated_quality_summary"] = summary
    data["automated_quality_records"] = quality_records

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    print("\nAUTOMATED GENERATION QUALITY ANALYSIS")
    print("=" * 55)

    for key, value in summary.items():
        print(f"{key}: {value}")

    for record in quality_records:
        print(
            "\nQUESTION:", record["question_id"],
            "\nCHECKS PASSED:", record["structural_checks_passed"],
            "\nEVIDENCE SENTENCES:", record["evidence_sentence_count"],
            "\nWARNINGS:", record["warnings"]
        )

    print("\nUPDATED REPORT:", report_path)


def main():

    print("INITIALIZING RETRIEVAL AND GENERATION...")

    searcher = BiomedicalReranker()
    generator = BiomedicalAnswerGenerator()

    records = []

    for number, question in enumerate(QUESTIONS, start=1):

        print("\n" + "=" * 70)
        print(f"QUESTION {number}: {question}")

        start_time = time.perf_counter()

        evidence = searcher.search(
            question,
            top_k=5,
            retrieval_k=20
        )

        result = generator.generate(
            question,
            evidence
        )

        elapsed = time.perf_counter() - start_time

        record = {
            "question_id": f"GEN_Q{number:03d}",
            "question": question,
            "retrieved_chunks": len(evidence),
            "retrieved_sources": list(dict.fromkeys(
                item["pmcid"] for item in evidence
            )),
            "answer": result["answer"],
            "citations": result["citations"],
            "unsupported_citations": result["unsupported_citations"],
            "generation_method": result["generation_method"],
            "answer_word_count": len(result["answer"].split()),
            "latency_seconds": round(elapsed, 3)
        }

        records.append(record)

        print("METHOD:", record["generation_method"])
        print("CITATIONS:", record["citations"])
        print("LATENCY:", record["latency_seconds"], "seconds")

    output = {
        "evaluation_name": "Biomedical Literature QA Generation Pilot",
        "evaluation_date_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "question_count": len(records),
        "generation_method_counts": {},
        "records": records
    }

    for record in records:

        method = record["generation_method"]

        output["generation_method_counts"][method] = (
            output["generation_method_counts"].get(method, 0) + 1
        )

    output_path = ROOT / "evaluation" / "generation_pilot_results.json"

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with output_path.open("w", encoding="utf-8") as file:
        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("\n" + "=" * 70)
    print("GENERATION EVALUATION COMPLETED")
    print("QUESTIONS:", len(records))
    print("METHOD COUNTS:", output["generation_method_counts"])
    print("REPORT:", output_path)


if __name__ == "__main__":

    if "--analyze-existing" in sys.argv:
        analyze_existing_report()
    else:
        main()
