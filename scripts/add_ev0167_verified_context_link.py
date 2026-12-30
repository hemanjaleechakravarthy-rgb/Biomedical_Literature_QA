import networkx as nx
from pathlib import Path


INPUT_GRAPH = Path(
    "data/knowledge_graph/biomedical_kg_with_ev0134.graphml"
)

OUTPUT_GRAPH = Path(
    "data/knowledge_graph/biomedical_kg_with_ev0134_ev0167_context.graphml"
)

SOURCE_CHUNK = "CHUNK:PMC2815699_chunk_0027"
EVIDENCE_NODE = "EVIDENCE:EV_0167"


def main():
    if not INPUT_GRAPH.exists():
        raise FileNotFoundError(INPUT_GRAPH)

    if OUTPUT_GRAPH.exists():
        raise FileExistsError(
            f"Output already exists. Refusing to overwrite: {OUTPUT_GRAPH}"
        )

    graph = nx.read_graphml(INPUT_GRAPH)

    if not graph.is_directed():
        raise ValueError("Expected a directed graph.")

    if not graph.has_node(SOURCE_CHUNK):
        raise ValueError(f"Missing source chunk: {SOURCE_CHUNK}")

    if not graph.has_node(EVIDENCE_NODE):
        raise ValueError(f"Missing evidence node: {EVIDENCE_NODE}")

    evidence = graph.nodes[EVIDENCE_NODE]

    if evidence.get("recovery_status") != "REPLACED_WITH_SOURCE_CONTEXT_FINDING":
        raise ValueError("Unexpected EV_0167 recovery status.")

    if evidence.get("source_verification_status") != "SOURCE_CONTEXT_VERIFIED":
        raise ValueError("EV_0167 source context is not verified.")

    if graph.has_edge(SOURCE_CHUNK, EVIDENCE_NODE):
        raise ValueError("An edge already exists between these nodes.")

    graph.add_edge(
        SOURCE_CHUNK,
        EVIDENCE_NODE,
        relationship_type="HAS_VERIFIED_SOURCE_CONTEXT",
        verification_method="MANUAL_ARTICLE_CONTEXT_REVIEW",
        context_role="REPLACEMENT_FINDING_SUPPORT",
        source_context_verified="true",
        is_original_evidence_chunk="false",
    )

    nx.write_graphml(graph, OUTPUT_GRAPH)

    print("EV_0167 SOURCE-CONTEXT LINK CREATED")
    print("Original graph:", INPUT_GRAPH)
    print("New graph:", OUTPUT_GRAPH)
    print("Source chunk:", SOURCE_CHUNK)
    print("Evidence node:", EVIDENCE_NODE)
    print("Relationship:", graph.edges[SOURCE_CHUNK, EVIDENCE_NODE])
    print("Nodes:", graph.number_of_nodes())
    print("Edges:", graph.number_of_edges())


if __name__ == "__main__":
    main()