
from pathlib import Path
import networkx as nx


DEFAULT_GRAPH_PATH = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "knowledge_graph"
    / "biomedical_kg_with_ev0134_ev0167_context.graphml"
)


class BiomedicalGraphRetriever:
    """
    Read-only Knowledge Graph enrichment for RAG retrieval results.

    Evidence is matched using exact chunk_id values.
    Graph evidence is supplementary metadata and does not independently
    become answer-generation evidence.
    """

    def __init__(self, graph_path=DEFAULT_GRAPH_PATH):
        self.graph_path = Path(graph_path)

        if not self.graph_path.is_file():
            raise FileNotFoundError(
                f"Knowledge Graph not found: {self.graph_path}"
            )

        self.graph = nx.read_graphml(self.graph_path)
        self.evidence_by_chunk = {}
        self._build_evidence_index()

    def _build_evidence_index(self):
        """Index evidence records by their exact source chunk ID."""

        for node_id, data in self.graph.nodes(data=True):

            if data.get("node_type") != "EVIDENCE":
                continue

            chunk_id = data.get("chunk_id")

            if not chunk_id:
                continue

            record = {
                "evidence_id": data.get("evidence_id", node_id),
                "chunk_id": chunk_id,
                "pmcid": data.get("pmcid"),
                "topic": data.get("topic"),
                "evidence_status": data.get("evidence_status"),
                "scientific_review_status": data.get(
                    "scientific_review_status", "MISSING"
                ),
                "source_verification_status": data.get(
                    "source_verification_status", "MISSING"
                ),
                "evidence_sentence": data.get("evidence_sentence", ""),
                "proposed_question": data.get("proposed_question", ""),
                "proposed_answer": data.get("proposed_answer", ""),
            }

            self.evidence_by_chunk.setdefault(
                chunk_id, []
            ).append(record)

    def enrich(self, retrieved_chunks):
        """
        Attach matching graph metadata to retrieved RAG chunks.

        Original retrieval records are copied, not modified.
        """

        enriched_results = []

        for chunk in retrieved_chunks:

            enriched_chunk = dict(chunk)
            chunk_id = chunk.get("chunk_id")

            matching_evidence = self.evidence_by_chunk.get(
                chunk_id, []
            )

            # Exclude rejected records from trusted evidence context.
            non_rejected = [
                item for item in matching_evidence
                if item["scientific_review_status"]
                != "REJECTED_AS_STANDALONE"
            ]

            trusted_evidence = [
                item for item in non_rejected
                if (
                    item["scientific_review_status"]
                    == "SCIENTIFICALLY_REVIEWED"
                    and item["source_verification_status"]
                    == "SOURCE_CONTEXT_VERIFIED"
                    and item["evidence_status"]
                    not in {
                        None,
                        "",
                        "REQUIRES_MANUAL_VERIFICATION"
                    }
                )
            ]

            enriched_chunk["graph_enrichment"] = {
                "matched_evidence_count": len(matching_evidence),
                "evidence_records": matching_evidence,
                "trusted_evidence_records": trusted_evidence,
                "topics": sorted({
                    item["topic"]
                    for item in matching_evidence
                    if item.get("topic")
                }),
            }

            enriched_results.append(enriched_chunk)

        return enriched_results

    def get_statistics(self):
        """Return basic graph-enrichment statistics."""

        return {
            "graph_nodes": self.graph.number_of_nodes(),
            "graph_edges": self.graph.number_of_edges(),
            "evidence_records": sum(
                len(records)
                for records in self.evidence_by_chunk.values()
            ),
            "chunks_with_evidence": len(self.evidence_by_chunk),
        }
