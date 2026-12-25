
from pathlib import Path
import json
import numpy as np
import faiss
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

ROOT = Path(__file__).resolve().parent.parent

INPUT_FILE = ROOT / "data" / "processed" / "chunks.jsonl"
VECTOR_DIR = ROOT / "data" / "vector_db"

INDEX_FILE = VECTOR_DIR / "biomedical_faiss.index"
METADATA_FILE = VECTOR_DIR / "chunks_metadata.jsonl"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
BATCH_SIZE = 16

VECTOR_DIR.mkdir(parents=True, exist_ok=True)

print("Loading chunks...")

chunks = []

with INPUT_FILE.open("r", encoding="utf-8") as file:
    for line in file:
        chunks.append(json.loads(line))

if not chunks:
    raise ValueError("No chunks found.")

print("Total chunks:", len(chunks))

texts = [chunk["text"] for chunk in chunks]

print("\nLoading embedding model...")
model = SentenceTransformer(MODEL_NAME)

print("\nGenerating embeddings...")

embeddings = model.encode(
    texts,
    batch_size=BATCH_SIZE,
    show_progress_bar=True,
    convert_to_numpy=True,
    normalize_embeddings=True
)

embeddings = np.asarray(embeddings, dtype=np.float32)

if embeddings.shape != (len(chunks), 384):
    raise ValueError(f"Unexpected embedding shape: {embeddings.shape}")

if not np.isfinite(embeddings).all():
    raise ValueError("Embeddings contain invalid numerical values.")

print("\nBuilding FAISS index...")

index = faiss.IndexFlatIP(embeddings.shape[1])
index.add(embeddings)

faiss.write_index(index, str(INDEX_FILE))

print("\nSaving chunk metadata...")

with METADATA_FILE.open("w", encoding="utf-8") as file:
    for chunk in chunks:
        file.write(json.dumps(chunk, ensure_ascii=False) + "\n")

print("\nVECTOR INDEX SUMMARY")
print("Total chunks:", len(chunks))
print("Embedding dimensions:", embeddings.shape[1])
print("FAISS vectors:", index.ntotal)
print("Index type:", type(index).__name__)
print("Index file:", INDEX_FILE)
print("Metadata file:", METADATA_FILE)
print("Embedding model:", MODEL_NAME)
