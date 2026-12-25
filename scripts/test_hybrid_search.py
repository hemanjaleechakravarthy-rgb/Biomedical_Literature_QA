
from pathlib import Path
import json
import re
import faiss
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent

INDEX_FILE = ROOT / "data" / "vector_db" / "biomedical_faiss.index"
METADATA_FILE = ROOT / "data" / "vector_db" / "chunks_metadata.jsonl"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

TOP_K = 5
RETRIEVAL_K = 10
RRF_K = 60


def tokenize(text):
    return re.findall(r"[a-zA-Z0-9]+", text.lower())


print("Loading FAISS index...")
dense_index = faiss.read_index(str(INDEX_FILE))

print("Loading chunk metadata...")
chunks = []

with METADATA_FILE.open("r", encoding="utf-8") as file:
    for line in file:
        chunks.append(json.loads(line))

if dense_index.ntotal != len(chunks):
    raise ValueError("FAISS index and metadata counts do not match.")

print("Total chunks:", len(chunks))

print("\nBuilding BM25 index...")
tokenized_corpus = [
    tokenize(chunk["text"]) for chunk in chunks
]
bm25 = BM25Okapi(tokenized_corpus)

print("\nLoading embedding model...")
model = SentenceTransformer(MODEL_NAME)

print("\nHybrid retrieval system is ready.")


while True:
    query = input("\nEnter your biomedical query (or type exit): ").strip()

    if query.lower() == "exit":
        break

    if not query:
        print("Please enter a query.")
        continue

    # Dense retrieval
    query_vector = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True
    ).astype("float32")

    dense_scores, dense_indices = dense_index.search(
        query_vector, RETRIEVAL_K
    )

    # Sparse retrieval
    query_tokens = tokenize(query)
    sparse_scores = bm25.get_scores(query_tokens)

    sparse_indices = sparse_scores.argsort()[::-1][:RETRIEVAL_K]

    # Reciprocal Rank Fusion
    rrf_scores = {}
    dense_ranks = {}
    sparse_ranks = {}

    for rank, idx in enumerate(dense_indices[0], start=1):
        if idx < 0:
            continue

        rrf_scores[idx] = rrf_scores.get(idx, 0) + (
            1 / (RRF_K + rank)
        )
        dense_ranks[idx] = rank

    for rank, idx in enumerate(sparse_indices, start=1):
        if idx < 0:
            continue

        rrf_scores[idx] = rrf_scores.get(idx, 0) + (
            1 / (RRF_K + rank)
        )
        sparse_ranks[idx] = rank

    final_indices = sorted(
        rrf_scores,
        key=rrf_scores.get,
        reverse=True
    )[:TOP_K]

    print("\nTOP", TOP_K, "HYBRID SEARCH RESULTS")
    print("=" * 70)

    for rank, idx in enumerate(final_indices, start=1):
        chunk = chunks[idx]

        print(f"\nRank: {rank}")
        print(f"RRF score: {rrf_scores[idx]:.6f}")
        print(f"Dense rank: {dense_ranks.get(idx, 'Not retrieved')}")
        print(f"BM25 rank: {sparse_ranks.get(idx, 'Not retrieved')}")
        print(f"PMCID: {chunk.get('pmcid', 'N/A')}")
        print(f"Title: {chunk.get('title', 'N/A')}")
        print(f"Chunk ID: {chunk.get('chunk_id', 'N/A')}")
        print("\nRetrieved passage:")
        print(chunk.get("text", ""))

        print("-" * 70)
