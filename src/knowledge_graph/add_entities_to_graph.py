
import json
from collections import defaultdict, Counter
from pathlib import Path

import networkx as nx


BASE_GRAPH = Path("data/knowledge_graph/biomedical_kg.graphml")
DETECTIONS_FILE = Path("data/knowledge_graph/detected_entities.json")

OUTPUT_GRAPHML = Path(
    "data/knowledge_graph/biomedical_kg_with_entities.graphml"
)
OUTPUT_JSON = Path(
    "data/knowledge_graph/biomedical_kg_with_entities.json"
)
REPORT_FILE = Path(
    "evaluation/entity_graph_build_report.json"
)


def main():
    print("Loading existing knowledge graph...")

    graph = nx.read_graphml(BASE_GRAPH)

    if not isinstance(graph, nx.MultiDiGraph):
        graph = nx.MultiDiGraph(graph)

    original_nodes = graph.number_of_nodes()
    original_edges = graph.number_of_edges()

    print("Original nodes:", original_nodes)
    print("Original relationships:", original_edges)

    with open(DETECTIONS_FILE, encoding="utf-8") as f:
        records = json.load(f)

    # Aggregate all mentions for each unique evidence-entity pair.
    pairs = defaultdict(list)
    entity_types = {}

    for record in records:
        evidence_id = "EVIDENCE:" + record["evidence_id"]

        if evidence_id not in graph:
            raise ValueError(
                f"Evidence node missing: {evidence_id}"
            )

        for detection in record.get("detections", []):
            name = detection["entity_name"]
            entity_type = detection["entity_type"]

            if name in entity_types and entity_types[name] != entity_type:
                raise ValueError(
                    f"Conflicting entity types for {name}"
                )

            entity_types[name] = entity_type

            entity_id = "ENTITY:" + name

            pairs[(evidence_id, entity_id)].append({
                "matched_alias": detection["matched_alias"],
                "matched_in": detection["matched_in"],
                "match_start": detection["match_start"],
                "match_end": detection["match_end"],
            })

    print("Unique entities:", len(entity_types))
    print("Unique evidence-entity pairs:", len(pairs))

    # Add canonical Entity nodes.
    for name, entity_type in sorted(entity_types.items()):
        entity_id = "ENTITY:" + name

        graph.add_node(
            entity_id,
            node_type="ENTITY",
            entity_name=name,
            entity_type=entity_type,
            extraction_method="CURATED_LEXICON_MATCH",
            scientific_validation="NOT_CLAIMED",
        )

    # Add one MENTIONS edge per unique pair.
    review_counts = Counter()
    mention_count = 0

    for (evidence_id, entity_id), mentions in sorted(pairs.items()):
        aliases = sorted({
            item["matched_alias"] for item in mentions
        })

        sources = sorted({
            item["matched_in"] for item in mentions
        })

        graph.add_edge(
            evidence_id,
            entity_id,
            relationship_type="MENTIONS",
            matched_aliases=json.dumps(aliases),
            matched_sources=json.dumps(sources),
            mention_count=str(len(mentions)),
            mention_details=json.dumps(
                mentions, ensure_ascii=False
            ),
            extraction_method="CURATED_LEXICON_MATCH",
            scientific_validation="NOT_CLAIMED",
        )

        mention_count += 1

        # Count the scientific review status of the source evidence.
        status = graph.nodes[evidence_id].get(
            "scientific_review_status",
            "UNKNOWN"
        )
        review_counts[str(status)] += 1

    # Validate graph structure.
    entity_nodes = [
        n for n, data in graph.nodes(data=True)
        if data.get("node_type") == "ENTITY"
    ]

    mentions_edges = [
        (u, v, data)
        for u, v, data in graph.edges(data=True)
        if data.get("relationship_type") == "MENTIONS"
    ]

    if len(entity_nodes) != len(entity_types):
        raise ValueError("Entity node count validation failed.")

    if len(mentions_edges) != len(pairs):
        raise ValueError("MENTIONS relationship count validation failed.")

    if graph.number_of_nodes() != original_nodes + len(entity_types):
        raise ValueError("Unexpected node count.")

    if graph.number_of_edges() != original_edges + len(pairs):
        raise ValueError("Unexpected relationship count.")

    # Export without overwriting the original graph.
    nx.write_graphml(graph, OUTPUT_GRAPHML)

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(
            nx.node_link_data(graph),
            f,
            ensure_ascii=False,
            indent=2
        )

    report = {
        "original_nodes": original_nodes,
        "original_relationships": original_edges,
        "entity_nodes_added": len(entity_nodes),
        "mentions_relationships_added": len(mentions_edges),
        "final_nodes": graph.number_of_nodes(),
        "final_relationships": graph.number_of_edges(),
        "unique_entities": len(entity_types),
        "unique_evidence_entity_pairs": len(pairs),
        "review_status_counts_for_mentions": dict(review_counts),
        "biological_relationships_created": 0,
        "scientific_validation_claimed": False,
        "original_graph_preserved": True,
        "validation": "PASSED",
    }

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("\n===== ENTITY GRAPH BUILD REPORT =====")

    for key, value in report.items():
        print(f"{key}: {value}")

    print("\nEntity-enhanced graph exported successfully.")


if __name__ == "__main__":
    main()
