
from pathlib import Path
import json
import faiss
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parent.parent

INDEX_FILE = ROOT / "data" / "vector_db" / "biomedical_faiss.index"
METADATA_FILE = ROOT / "data" / "vector_db" / "chunks_metadata.jsonl"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
TOP_K = 5

print("Loading FAISS index...")
index = faiss.read_index(str(INDEX_FILE))

print("Loading chunk metadata...")
metadata = []

with METADATA_FILE.open("r", encoding="utf-8") as file:
    for line in file:
        metadata.append(json.loads(line))

if index.ntotal != len(metadata):
    raise ValueError("FAISS index and metadata counts do not match.")

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

print("\nSemantic Search is ready.")

while True:
    query = input("\nEnter your biomedical query (or type exit): ").strip()

    if query.lower() == "exit":
        break

    if not query:
        print("Please enter a query.")
        continue

    query_vector = model.encode(
        [query],
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    query_vector = query_vector.astype("float32")

    scores, indices = index.search(query_vector, TOP_K)

    print("\nTOP", TOP_K, "SEARCH RESULTS")
    print("=" * 70)

    for rank, (score, idx) in enumerate(
        zip(scores[0], indices[0]), start=1
    ):
        if idx < 0:
            continue

        chunk = metadata[idx]

        print(f"\nRank: {rank}")
        print(f"Similarity score: {score:.4f}")
        print(f"PMCID: {chunk.get('pmcid', 'N/A')}")
        print(f"Title: {chunk.get('title', 'N/A')}")
        print(f"Chunk ID: {chunk.get('chunk_id', 'N/A')}")
        print("\nRetrieved passage:")
        print(chunk.get("text", "Text field not found."))
        print("-" * 70)
