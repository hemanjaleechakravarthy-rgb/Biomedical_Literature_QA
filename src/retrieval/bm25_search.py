from pathlib import Path
import json
import re

from rank_bm25 import BM25Okapi


ROOT = Path(__file__).resolve().parents[2]
METADATA_FILE = ROOT / "data" / "vector_db" / "chunks_metadata.jsonl"


def tokenize(text):
    return re.findall(r"[a-zA-Z0-9]+", text.lower())


class BM25Search:

    def __init__(self):

        if not METADATA_FILE.exists():
            raise FileNotFoundError(METADATA_FILE)

        with METADATA_FILE.open("r", encoding="utf-8") as file:
            self.chunks = [json.loads(line) for line in file if line.strip()]

        if not self.chunks:
            raise ValueError("No chunk metadata found.")

        tokenized_corpus = [
            tokenize(chunk["text"])
            for chunk in self.chunks
        ]

        self.bm25 = BM25Okapi(tokenized_corpus)

    def search(self, query: str, top_k: int = 5):

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        scores = self.bm25.get_scores(tokenize(query))

        top_indices = scores.argsort()[::-1][:top_k]

        results = []

        for idx in top_indices:
            chunk = self.chunks[idx]

            results.append({
                "score": float(scores[idx]),
                "pmcid": chunk.get("pmcid"),
                "title": chunk.get("title"),
                "chunk_id": chunk.get("chunk_id"),
                "text": chunk.get("text")
            })

        return results