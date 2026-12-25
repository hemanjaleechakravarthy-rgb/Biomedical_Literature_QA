
from pathlib import Path
import json
import re
import faiss
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer, CrossEncoder

ROOT = Path(__file__).resolve().parent.parent

INDEX_FILE = ROOT / "data" / "vector_db" / "biomedical_faiss.index"
METADATA_FILE = ROOT / "data" / "vector_db" / "chunks_metadata.jsonl"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

RETRIEVAL_K = 20
TOP_K = 5
RRF_K = 60


def tokenize(text):
    return re.findall(r"[a-zA-Z0-9]+", text.lower())


print("Loading FAISS index...")
dense_index = faiss.read_index(str(INDEX_FILE))

print("Loading metadata...")
chunks = []

with METADATA_FILE.open("r", encoding="utf-8") as file:
    for line in file:
        chunks.append(json.loads(line))

if dense_index.ntotal != len(chunks):
    raise ValueError("FAISS index and metadata counts do not match.")

print("Total chunks:", len(chunks))

print("\nBuilding BM25 index...")
bm25 = BM25Okapi([
    tokenize(chunk["text"]) for chunk in chunks
])

print("\nLoading embedding model...")
embedding_model = SentenceTransformer(EMBEDDING_MODEL)

print("\nLoading cross-encoder reranker...")
reranker = CrossEncoder(RERANKER_MODEL)

print("\nHybrid retrieval + reranking system ready.")

while True:
    query = input("\nEnter biomedical query (or type exit): ").strip()

    if query.lower() == "exit":
        break

    if not query:
        print("Please enter a query.")
        continue

    # Dense retrieval
    query_vector = embedding_model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True
    ).astype("float32")

    _, dense_indices = dense_index.search(
        query_vector, RETRIEVAL_K
    )

    # Sparse retrieval
    sparse_scores = bm25.get_scores(tokenize(query))
    sparse_indices = sparse_scores.argsort()[::-1][:RETRIEVAL_K]

    # Reciprocal Rank Fusion
    rrf_scores = {}

    for rank, idx in enumerate(dense_indices[0], start=1):
        if idx >= 0:
            rrf_scores[idx] = rrf_scores.get(idx, 0) + (
                1 / (RRF_K + rank)
            )

    for rank, idx in enumerate(sparse_indices, start=1):
        rrf_scores[idx] = rrf_scores.get(idx, 0) + (
            1 / (RRF_K + rank)
        )

    candidate_indices = sorted(
        rrf_scores,
        key=rrf_scores.get,
        reverse=True
    )[:RETRIEVAL_K]

    # Cross-encoder reranking
    pairs = [
        (query, chunks[idx]["text"])
        for idx in candidate_indices
    ]

    rerank_scores = reranker.predict(
        pairs,
        batch_size=8,
        show_progress_bar=True
    )

    ranked_results = sorted(
        zip(candidate_indices, rerank_scores),
        key=lambda item: float(item[1]),
        reverse=True
    )

    print("\nTOP", TOP_K, "RERANKED RESULTS")
    print("=" * 70)

    for rank, (idx, score) in enumerate(
        ranked_results[:TOP_K], start=1
    ):
        chunk = chunks[idx]

        print(f"\nRank: {rank}")
        print(f"Reranker score: {float(score):.4f}")
        print(f"RRF score: {rrf_scores[idx]:.6f}")
        print(f"PMCID: {chunk.get('pmcid', 'N/A')}")
        print(f"Title: {chunk.get('title', 'N/A')}")
        print(f"Chunk ID: {chunk.get('chunk_id', 'N/A')}")
        print("\nRetrieved passage:")
        print(chunk.get("text", ""))

        print("-" * 70)
