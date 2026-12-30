
from pathlib import Path

import networkx as nx

from src.knowledge_graph.entity_lexicon import ENTITY_LEXICON
from src.knowledge_graph.entity_extractor import alias_pattern


ROOT = Path(__file__).resolve().parents[2]

GRAPH_FILE = (
    ROOT
    / "data"
    / "knowledge_graph"
    / "biomedical_kg_with_ev0134_ev0167_context.graphml"
)


class GraphRetriever:

    def __init__(self, graph_path=GRAPH_FILE):

        graph_path = Path(graph_path)

        if not graph_path.exists():
            raise FileNotFoundError(graph_path)

        self.graph = nx.read_graphml(graph_path)

        self.entity_patterns = []

        for entity in ENTITY_LEXICON:
            for alias in entity["aliases"]:
                self.entity_patterns.append({
                    "canonical_name": entity["name"],
                    "entity_type": entity["type"],
                    "pattern": alias_pattern(alias),
                })

        self.entity_patterns.sort(
            key=lambda item: len(item["pattern"].pattern),
            reverse=True
        )

    def identify_entities(self, query):

        if not query or not query.strip():
            raise ValueError("Question cannot be empty.")

        detected = []

        for item in self.entity_patterns:

            if item["pattern"].search(query):

                entity_id = "ENTITY:" + item["canonical_name"]

                if (
                    entity_id in self.graph
                    and entity_id not in detected
                ):
                    detected.append(entity_id)

        return detected

    @staticmethod
    def is_eligible_for_standalone_qa(
        record,
        provenance_type="ORIGINAL_EVIDENCE",
        relationship_data=None,
    ):
        """Apply provenance-specific standalone QA eligibility."""

        scientifically_eligible = (
            record.get("scientific_review_status")
            == "SCIENTIFICALLY_REVIEWED"
            and record.get("scientific_decision")
            == "RETAIN_QA_CANDIDATE"
            and record.get("qa_suitability")
            == "CANDIDATE_PENDING_QUESTION_AND_ANSWER_VALIDATION"
            and record.get("source_verification_status")
            == "SOURCE_CONTEXT_VERIFIED"
        )

        if not scientifically_eligible:
            return False

        if provenance_type == "ORIGINAL_EVIDENCE":
            return (
                record.get("evidence_status")
                != "REQUIRES_MANUAL_VERIFICATION"
                and record.get("recovery_status")
                != "NOT_FOUND_IN_ARTICLE"
            )

        if provenance_type == "VERIFIED_SOURCE_CONTEXT":
            relationship_data = relationship_data or {}

            return (
                record.get("recovery_status")
                == "REPLACED_WITH_SOURCE_CONTEXT_FINDING"
                and record.get("source_context_verified") in (True, "true")
                and relationship_data.get("relationship_type")
                == "HAS_VERIFIED_SOURCE_CONTEXT"
                and relationship_data.get("context_role")
                == "REPLACEMENT_FINDING_SUPPORT"
                and relationship_data.get("source_context_verified")
                == "true"
                and relationship_data.get("is_original_evidence_chunk")
                == "false"
            )

        return False

    def _get_chunk_record(
        self,
        evidence,
        evidence_id,
        chunk_id,
        entity_id,
        provenance_type,
        relationship_data,
    ):

        chunk = self.graph.nodes[chunk_id]

        text = chunk.get("text", "")

        if not text.strip():
            return None

        return {
            **evidence,

            "text": text,
            "chunk_id": chunk.get("chunk_id"),
            "pmcid": chunk.get("pmcid"),
            "title": chunk.get("title"),

            "matched_entity": entity_id,
            "evidence_node_id": evidence_id,
            "source_chunk_node_id": chunk_id,

            "provenance_type": provenance_type,
            "provenance_relationship": relationship_data.get(
                "relationship_type"
            ),

            "standalone_qa_eligible":
                self.is_eligible_for_standalone_qa(
                    evidence,
                    provenance_type,
                    relationship_data,
                ),
        }

    def retrieve(self, query, max_evidence=10):

        if not query or not query.strip():
            raise ValueError("Question cannot be empty.")

        if max_evidence < 1:
            raise ValueError("max_evidence must be positive.")

        entity_ids = self.identify_entities(query)

        results = []
        seen_records = set()

        for entity_id in entity_ids:

            # ENTITY <- MENTIONS <- EVIDENCE
            for evidence_id in self.graph.predecessors(
                entity_id
            ):

                evidence_node = self.graph.nodes[evidence_id]

                if evidence_node.get("node_type") != "EVIDENCE":
                    continue

                evidence = dict(evidence_node)

                # Retrieve original evidence chunks separately.
                for chunk_id in self.graph.predecessors(
                    evidence_id
                ):

                    chunk = self.graph.nodes[chunk_id]

                    if chunk.get("node_type") != "CHUNK":
                        continue

                    edge_data = self.graph.edges[
                        chunk_id, evidence_id
                    ]

                    if edge_data.get(
                        "relationship_type"
                    ) != "HAS_EVIDENCE":
                        continue

                    key = (
                        evidence_id,
                        chunk_id,
                        "ORIGINAL_EVIDENCE",
                    )

                    if key in seen_records:
                        continue

                    seen_records.add(key)

                    record = self._get_chunk_record(
                        evidence,
                        evidence_id,
                        chunk_id,
                        entity_id,
                        "ORIGINAL_EVIDENCE",
                        edge_data,
                    )

                    if record:
                        results.append(record)

                # Retrieve verified source-context chunks separately.
                for chunk_id in self.graph.predecessors(
                    evidence_id
                ):

                    chunk = self.graph.nodes[chunk_id]

                    if chunk.get("node_type") != "CHUNK":
                        continue

                    edge_data = self.graph.edges[
                        chunk_id, evidence_id
                    ]

                    if edge_data.get(
                        "relationship_type"
                    ) != "HAS_VERIFIED_SOURCE_CONTEXT":
                        continue

                    if edge_data.get(
                        "source_context_verified"
                    ) != "true":
                        continue

                    key = (
                        evidence_id,
                        chunk_id,
                        "VERIFIED_SOURCE_CONTEXT",
                    )

                    if key in seen_records:
                        continue

                    seen_records.add(key)

                    record = self._get_chunk_record(
                        evidence,
                        evidence_id,
                        chunk_id,
                        entity_id,
                        "VERIFIED_SOURCE_CONTEXT",
                        edge_data,
                    )

                    if record:
                        results.append(record)

        # Keep original evidence and verified context distinguishable.
        results.sort(
            key=lambda item: (
                item["standalone_qa_eligible"],
                item["provenance_type"]
                == "VERIFIED_SOURCE_CONTEXT",
                item.get("source_verification_status")
                == "SOURCE_CONTEXT_VERIFIED",
            ),
            reverse=True,
        )

        return results[:max_evidence]
