
from pathlib import Path
import json
import csv
import re
import time
import faiss
import numpy as np

from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder

ROOT = Path(__file__).resolve().parent.parent

INDEX_FILE = ROOT / "data/vector_db/biomedical_faiss.index"
METADATA_FILE = ROOT / "data/vector_db/chunks_metadata.jsonl"
QUESTIONS_FILE = ROOT / "evaluation/pilot_questions.json"

OUTPUT_JSON = ROOT / "evaluation/retrieval_benchmark_results.json"
OUTPUT_CSV = ROOT / "evaluation/retrieval_benchmark_per_question.csv"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

RETRIEVAL_K = 20
RRF_K = 60
METRIC_K = (5, 10)


def tokenize(text):
    return re.findall(r"[a-zA-Z0-9]+", text.lower())


def get_relevant_ids(question):
    ids = question.get("relevant_chunk_ids", [])
    if isinstance(ids, str):
        ids = [ids]
    return set(ids)


def calculate_metrics(ranked_ids, relevant_ids):
    results = {}

    if not relevant_ids:
        return results

    for k in METRIC_K:
        top_ids = ranked_ids[:k]

        relevant_found = sum(
            1 for chunk_id in top_ids if chunk_id in relevant_ids
        )

        results[f"Recall@{k}"] = relevant_found / len(relevant_ids)

        dcg = sum(
            1 / np.log2(rank + 1)
            for rank, chunk_id in enumerate(top_ids, start=1)
            if chunk_id in relevant_ids
        )

        ideal_relevant = min(len(relevant_ids), k)

        idcg = sum(
            1 / np.log2(rank + 1)
            for rank in range(1, ideal_relevant + 1)
        )

        results[f"nDCG@{k}"] = dcg / idcg if idcg else 0.0

    reciprocal_rank = 0.0

    for rank, chunk_id in enumerate(ranked_ids, start=1):
        if chunk_id in relevant_ids:
            reciprocal_rank = 1 / rank
            break

    results["MRR"] = reciprocal_rank

    return results


def reciprocal_rank_fusion(dense_indices, sparse_indices):
    scores = {}

    for rank, idx in enumerate(dense_indices, start=1):
        if idx >= 0:
            scores[idx] = scores.get(idx, 0.0) + 1 / (RRF_K + rank)

    for rank, idx in enumerate(sparse_indices, start=1):
        if idx >= 0:
            scores[idx] = scores.get(idx, 0.0) + 1 / (RRF_K + rank)

    return sorted(scores, key=scores.get, reverse=True)



def aggregate(rows, methods):
    summary = {}

    for method in methods:
        summary[method] = {}

        for metric in (
            "Recall@5",
            "Recall@10",
            "MRR",
            "nDCG@5",
            "nDCG@10"
        ):
            values = [
                row["retrieval"][method][metric]
                for row in rows
                if metric in row["retrieval"].get(method, {})
            ]

            summary[method][metric] = (
                float(np.mean(values)) if values else None
            )

    return summary


def main():
    start_time = time.time()

    print("=" * 65)
    print("BIOMEDICAL LITERATURE RETRIEVAL BENCHMARK")
    print("=" * 65)

    print("\nLoading evaluation questions...")
    with QUESTIONS_FILE.open(encoding="utf-8") as f:
        questions = json.load(f)

    print("Questions found:", len(questions))

    if not questions:
        raise ValueError("Evaluation question dataset is empty.")

    print("\nLoading FAISS index...")
    dense_index = faiss.read_index(str(INDEX_FILE))

    print("Loading chunk metadata...")
    chunks = []

    with METADATA_FILE.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                chunks.append(json.loads(line))

    if dense_index.ntotal != len(chunks):
        raise ValueError("FAISS index and metadata counts do not match.")

    if not chunks:
        raise ValueError("No corpus chunks found.")

    chunk_ids = [chunk.get("chunk_id") for chunk in chunks]

    if len(chunk_ids) != len(set(chunk_ids)):
        raise ValueError("Duplicate chunk IDs detected in metadata.")

    chunk_id_set = set(chunk_ids)
    chunk_lookup = {chunk_id: i for i, chunk_id in enumerate(chunk_ids)}

    print("Corpus chunks:", len(chunks))

    print("\nBuilding BM25 index...")
    bm25 = BM25Okapi([
        tokenize(chunk["text"]) for chunk in chunks
    ])

    print("\nLoading embedding model...")
    embedding_model = SentenceTransformer(EMBEDDING_MODEL)

    print("\nLoading cross-encoder...")
    reranker = CrossEncoder(RERANKER_MODEL)

    methods = ["Dense", "BM25", "Hybrid", "Hybrid_Reranker"]
    rows = []
    skipped = []
    valid_count = 0

    print("\nStarting benchmark...")
    print("-" * 65)

    for number, question in enumerate(questions, start=1):
        question_id = question.get("question_id", f"Q{number:03d}")
        query = question.get("question", "").strip()
        relevant_ids = get_relevant_ids(question)

        if not query:
            skipped.append({
                "question_id": question_id,
                "reason": "Missing question text"
            })
            continue

        if not relevant_ids:
            skipped.append({
                "question_id": question_id,
                "reason": "No relevant chunk IDs"
            })
            continue

        unknown_ids = relevant_ids - chunk_id_set

        if unknown_ids:
            skipped.append({
                "question_id": question_id,
                "reason": "Relevant chunk IDs missing from corpus",
                "unknown_chunk_ids": sorted(unknown_ids)
            })
            continue

        valid_count += 1

        # Dense retrieval
        query_vector = embedding_model.encode(
            [query],
            convert_to_numpy=True,
            normalize_embeddings=True
        ).astype("float32")

        _, dense_indices = dense_index.search(
            query_vector, min(RETRIEVAL_K, len(chunks))
        )

        dense_ranked = [
            int(idx) for idx in dense_indices[0] if idx >= 0
        ]

        # BM25 retrieval
        sparse_scores = bm25.get_scores(tokenize(query))

        sparse_ranked = [
            int(idx)
            for idx in np.argsort(sparse_scores)[::-1][:RETRIEVAL_K]
        ]

        # Hybrid RRF retrieval
        hybrid_candidates = reciprocal_rank_fusion(
            dense_ranked,
            sparse_ranked
        )[:RETRIEVAL_K]

        # Cross-encoder reranking
        pairs = [
            (query, chunks[idx]["text"])
            for idx in hybrid_candidates
        ]

        rerank_scores = reranker.predict(
            pairs,
            batch_size=8,
            show_progress_bar=False
        )

        reranked = sorted(
            zip(hybrid_candidates, rerank_scores),
            key=lambda item: float(item[1]),
            reverse=True
        )

        reranked_indices = [idx for idx, score in reranked]

        rankings = {
            "Dense": dense_ranked,
            "BM25": sparse_ranked,
            "Hybrid": hybrid_candidates,
            "Hybrid_Reranker": reranked_indices
        }

        row = {
            "question_id": question_id,
            "question": query,
            "relevant_chunk_count": len(relevant_ids),
            "retrieval": {}
        }

        for method in methods:
            ranked_ids = [
                chunks[idx]["chunk_id"]
                for idx in rankings[method]
            ]

            metrics = calculate_metrics(ranked_ids, relevant_ids)

            row["retrieval"][method] = metrics

        rows.append(row)

        print(
            f"[{valid_count}/{len(questions)}] {question_id} completed"
        )

    if not rows:
        raise ValueError(
            "No valid questions. Check question IDs and relevant chunk IDs."
        )

    summary = aggregate(rows, methods)

    output = {
        "project": "Biomedical Literature Question Answering",
        "domain": "Type 2 Diabetes Mellitus",
        "corpus_chunks": len(chunks),
        "questions_in_dataset": len(questions),
        "questions_evaluated": len(rows),
        "questions_skipped": len(skipped),
        "retrieval_candidate_k": RETRIEVAL_K,
        "rrf_constant": RRF_K,
        "embedding_model": EMBEDDING_MODEL,
        "reranker_model": RERANKER_MODEL,
        "metrics": summary,
        "skipped_questions": skipped,
        "per_question_results": rows,
        "elapsed_seconds": round(time.time() - start_time, 2)
    }

    with OUTPUT_JSON.open("w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)

    with OUTPUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)

        writer.writerow([
            "question_id",
            "method",
            "Recall@5",
            "Recall@10",
            "MRR",
            "nDCG@5",
            "nDCG@10"
        ])

        for row in rows:
            for method in methods:
                metrics = row["retrieval"][method]

                writer.writerow([
                    row["question_id"],
                    method,
                    metrics["Recall@5"],
                    metrics["Recall@10"],
                    metrics["MRR"],
                    metrics["nDCG@5"],
                    metrics["nDCG@10"]
                ])

    print("\n" + "=" * 65)
    print("BENCHMARK RESULTS")
    print("=" * 65)

    print(
        f"{'METHOD':<20}"
        f"{'R@5':>9}"
        f"{'R@10':>9}"
        f"{'MRR':>9}"
        f"{'nDCG@5':>10}"
        f"{'nDCG@10':>10}"
    )

    for method in methods:
        m = summary[method]

        print(
            f"{method:<20}"
            f"{m['Recall@5']:>9.4f}"
            f"{m['Recall@10']:>9.4f}"
            f"{m['MRR']:>9.4f}"
            f"{m['nDCG@5']:>10.4f}"
            f"{m['nDCG@10']:>10.4f}"
        )

    print("\nQuestions evaluated:", len(rows))
    print("Questions skipped:", len(skipped))
    print("Corpus chunks:", len(chunks))
    print("Elapsed seconds:", output["elapsed_seconds"])
    print("\nJSON:", OUTPUT_JSON)
    print("CSV:", OUTPUT_CSV)
    print("\nRESULT: BENCHMARK COMPLETED")


if __name__ == "__main__":
    main()
