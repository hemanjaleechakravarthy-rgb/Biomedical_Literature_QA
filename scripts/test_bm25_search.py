
from pathlib import Path
import json
import re
from rank_bm25 import BM25Okapi

ROOT = Path(__file__).resolve().parent.parent

METADATA_FILE = ROOT / "data" / "vector_db" / "chunks_metadata.jsonl"

TOP_K = 5

def tokenize(text):
    return re.findall(r"[a-zA-Z0-9]+", text.lower())

print("Loading chunk metadata...")

chunks = []

with METADATA_FILE.open("r", encoding="utf-8") as file:
    for line in file:
        chunks.append(json.loads(line))

print("Total chunks:", len(chunks))

print("\nTokenizing documents...")

tokenized_corpus = [
    tokenize(chunk["text"])
    for chunk in chunks
]

print("\nBuilding BM25 index...")

bm25 = BM25Okapi(tokenized_corpus)

print("\nBM25 search is ready.")

while True:
    query = input("\nEnter your biomedical query (or type exit): ").strip()

    if query.lower() == "exit":
        break

    if not query:
        print("Please enter a query.")
        continue

    query_tokens = tokenize(query)

    scores = bm25.get_scores(query_tokens)

    top_indices = scores.argsort()[::-1][:TOP_K]

    print("\nTOP", TOP_K, "BM25 RESULTS")
    print("=" * 70)

    for rank, idx in enumerate(top_indices, start=1):

        chunk = chunks[idx]

        print(f"\nRank: {rank}")
        print(f"BM25 score: {scores[idx]:.4f}")
        print(f"PMCID: {chunk.get('pmcid', 'N/A')}")
        print(f"Title: {chunk.get('title', 'N/A')}")
        print(f"Chunk ID: {chunk.get('chunk_id', 'N/A')}")
        print("\nRetrieved passage:")
        print(chunk.get("text", ""))
        print("-" * 70)
