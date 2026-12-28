from src.retrieval.semantic_search import SemanticSearch
from src.retrieval.bm25_search import BM25Search


RRF_K = 60


class HybridSearch:

    def __init__(self):
        self.dense = SemanticSearch()
        self.sparse = BM25Search()

    def search(self, query: str, top_k: int = 5):

        if not query or not query.strip():
            raise ValueError("Search query cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be at least 1.")

        dense_results = self.dense.search(query, top_k=top_k * 2)
        sparse_results = self.sparse.search(query, top_k=top_k * 2)

        scores = {}
        records = {}

        for results in (dense_results, sparse_results):
            for rank, result in enumerate(results, start=1):
                chunk_id = result["chunk_id"]

                if chunk_id is None:
                    raise ValueError("Retrieved chunk is missing chunk_id.")

                scores[chunk_id] = scores.get(chunk_id, 0.0) + (
                    1.0 / (RRF_K + rank)
                )

                records[chunk_id] = result

        ranked_ids = sorted(
            scores,
            key=scores.get,
            reverse=True
        )

        return [
            {
                **records[chunk_id],
                "rrf_score": scores[chunk_id]
            }
            for chunk_id in ranked_ids[:top_k]
        ]