from sentence_transformers import CrossEncoder

from src.retrieval.hybrid_search import HybridSearch


RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"


class BiomedicalReranker:

    def __init__(self):
        self.hybrid = HybridSearch()
        self.model = CrossEncoder(RERANKER_MODEL)

    def search(self, query: str, top_k: int = 5, retrieval_k: int = 20):

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k < 1 or retrieval_k < 1:
            raise ValueError("top_k and retrieval_k must be positive.")

        candidates = self.hybrid.search(
            query,
            top_k=retrieval_k
        )

        if not candidates:
            return []

        pairs = [
            (query, chunk["text"])
            for chunk in candidates
        ]

        scores = self.model.predict(
            pairs,
            batch_size=8,
            show_progress_bar=False
        )

        ranked = sorted(
            zip(candidates, scores),
            key=lambda item: float(item[1]),
            reverse=True
        )

        return [
            {
                **chunk,
                "reranker_score": float(score)
            }
            for chunk, score in ranked[:top_k]
        ]