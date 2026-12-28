from pathlib import Path
import json

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer


ROOT = Path(__file__).resolve().parents[2]

INDEX_FILE = ROOT / "data" / "vector_db" / "biomedical_faiss.index"
METADATA_FILE = ROOT / "data" / "vector_db" / "chunks_metadata.jsonl"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


class SemanticSearch:

    def __init__(self):
        if not INDEX_FILE.exists():
            raise FileNotFoundError(INDEX_FILE)

        if not METADATA_FILE.exists():
            raise FileNotFoundError(METADATA_FILE)

        self.index = faiss.read_index(str(INDEX_FILE))

        with METADATA_FILE.open("r", encoding="utf-8") as file:
            self.metadata = [json.loads(line) for line in file]

        if self.index.ntotal != len(self.metadata):
            raise ValueError("FAISS index and metadata counts do not match.")

        self.model = SentenceTransformer(MODEL_NAME)

    def search(self, query: str, top_k: int = 5):

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        query_vector = self.model.encode(
            [query.strip()],
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        query_vector = np.asarray(query_vector, dtype=np.float32)

        scores, indices = self.index.search(
            query_vector,
            min(top_k, self.index.ntotal)
        )

        results = []

        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue

            results.append({
                "score": float(score),
                "pmcid": self.metadata[idx].get("pmcid"),
                "title": self.metadata[idx].get("title"),
                "chunk_id": self.metadata[idx].get("chunk_id"),
                "text": self.metadata[idx].get("text")
            })

        return results