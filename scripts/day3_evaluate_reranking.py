
import json
import math
from pathlib import Path

from src.retrieval.hybrid_search import HybridSearch
from src.retrieval.reranker import BiomedicalReranker


ROOT = Path(__file__).resolve().parent.parent

DATASET_FILE = ROOT / "evaluation" / "day3_reranking_pilot.json"
REPORT_FILE = ROOT / "evaluation" / "day3_reranking_report.json"

TOP_K = 5
RETRIEVAL_K = 20


def calculate_dcg(relevance_scores):
    return sum(
        (2 ** relevance - 1) / math.log2(rank + 1)
        for rank, relevance in enumerate(relevance_scores, start=1)
    )


def calculate_ndcg(relevance_scores, all_relevance_scores):
    ideal_scores = sorted(all_relevance_scores, reverse=True)[:TOP_K]

    ideal_dcg = calculate_dcg(ideal_scores)

    if ideal_dcg == 0:
        return 0.0

    return calculate_dcg(relevance_scores) / ideal_dcg


def main():
    print("=" * 65)
    print("DAY-3: HYBRID RETRIEVAL VS CROSS-ENCODER RERANKING")
    print("=" * 65)

    with DATASET_FILE.open("r", encoding="utf-8") as file:
        dataset = json.load(file)

    query = dataset["question"]

    relevance_map = {
        item["chunk_id"]: item["relevance"]
        for item in dataset["candidates"]
    }

    all_relevance_scores = list(relevance_map.values())

    print("\nEvaluation question:")
    print(query)

    print("\nLoading hybrid retrieval system...")
    hybrid = HybridSearch()

    print("Loading cross-encoder reranker...")
    reranker = BiomedicalReranker()

    print("\nRunning baseline hybrid retrieval...")
    baseline_results = hybrid.search(
        query,
        top_k=RETRIEVAL_K
    )

    print("Running cross-encoder reranking...")
    reranked_results = reranker.search(
        query,
        top_k=TOP_K,
        retrieval_k=RETRIEVAL_K
    )

    baseline_top5 = baseline_results[:TOP_K]

    baseline_grades = [
        relevance_map.get(result["chunk_id"], 0)
        for result in baseline_top5
    ]

    reranked_grades = [
        relevance_map.get(result["chunk_id"], 0)
        for result in reranked_results
    ]

    baseline_ndcg = calculate_ndcg(
        baseline_grades,
        all_relevance_scores
    )

    reranked_ndcg = calculate_ndcg(
        reranked_grades,
        all_relevance_scores
    )

    baseline_high = sum(grade == 2 for grade in baseline_grades)
    reranked_high = sum(grade == 2 for grade in reranked_grades)

    baseline_partial = sum(grade == 1 for grade in baseline_grades)
    reranked_partial = sum(grade == 1 for grade in reranked_grades)

    baseline_zero = sum(grade == 0 for grade in baseline_grades)
    reranked_zero = sum(grade == 0 for grade in reranked_grades)

    report = {
        "evaluation_id": dataset["evaluation_id"],
        "evaluation_type": dataset["evaluation_type"],
        "judgment_status": dataset["judgment_status"],
        "question": query,
        "top_k": TOP_K,
        "retrieval_k": RETRIEVAL_K,
        "baseline": {
            "method": "Hybrid dense + BM25 + RRF",
            "ndcg_at_5": baseline_ndcg,
            "relevance_grades": baseline_grades,
            "highly_relevant_count": baseline_high,
            "partially_relevant_count": baseline_partial,
            "irrelevant_count": baseline_zero,
            "results": [
                {
                    "rank": rank,
                    "chunk_id": result["chunk_id"],
                    "relevance": grade,
                    "rrf_score": result.get("rrf_score")
                }
                for rank, (result, grade) in enumerate(
                    zip(baseline_top5, baseline_grades),
                    start=1
                )
            ]
        },
        "reranked": {
            "method": "Hybrid dense + BM25 + RRF + Cross-Encoder",
            "ndcg_at_5": reranked_ndcg,
            "relevance_grades": reranked_grades,
            "highly_relevant_count": reranked_high,
            "partially_relevant_count": reranked_partial,
            "irrelevant_count": reranked_zero,
            "results": [
                {
                    "rank": rank,
                    "chunk_id": result["chunk_id"],
                    "relevance": grade,
                    "reranker_score": result.get("reranker_score"),
                    "rrf_score": result.get("rrf_score")
                }
                for rank, (result, grade) in enumerate(
                    zip(reranked_results, reranked_grades),
                    start=1
                )
            ]
        },
        "comparison": {
            "ndcg_at_5_difference": reranked_ndcg - baseline_ndcg,
            "highly_relevant_count_difference": reranked_high - baseline_high,
            "interpretation": (
                "Positive NDCG difference indicates improved ranking "
                "for this pilot query."
            )
        },
        "limitations": [
            "Single-query pilot evaluation only.",
            "Relevance judgments are provisional and not independently validated.",
            "All 20 candidate chunks were reviewed using their full available stored text by a single reviewer.",
            "Results must not be generalized to the full evaluation dataset."
        ]
    }

    with REPORT_FILE.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=4, ensure_ascii=False)

    print("\n" + "=" * 65)
    print("DAY-3 EVALUATION RESULTS")
    print("=" * 65)

    print("\nBASELINE HYBRID TOP 5")
    for item in report["baseline"]["results"]:
        print(
            f'{item["rank"]}. {item["chunk_id"]} '
            f'| Relevance: {item["relevance"]}'
        )

    print("\nCROSS-ENCODER RERANKED TOP 5")
    for item in report["reranked"]["results"]:
        print(
            f'{item["rank"]}. {item["chunk_id"]} '
            f'| Relevance: {item["relevance"]} '
            f'| Score: {item["reranker_score"]:.4f}'
        )

    print("\nMETRIC COMPARISON")
    print(f'Baseline NDCG@5 : {baseline_ndcg:.4f}')
    print(f'Reranked NDCG@5 : {reranked_ndcg:.4f}')
    print(
        "Difference       : "
        f'{reranked_ndcg - baseline_ndcg:+.4f}'
    )

    print("\nHIGHLY RELEVANT RESULTS")
    print(f"Baseline: {baseline_high}/5")
    print(f"Reranked: {reranked_high}/5")

    print("\nPARTIALLY RELEVANT RESULTS")
    print(f"Baseline: {baseline_partial}/5")
    print(f"Reranked: {reranked_partial}/5")

    print("\nIRRELEVANT RESULTS")
    print(f"Baseline: {baseline_zero}/5")
    print(f"Reranked: {reranked_zero}/5")

    print("\nReport saved to:")
    print(REPORT_FILE)


if __name__ == "__main__":
    main()
