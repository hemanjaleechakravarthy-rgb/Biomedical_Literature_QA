
"""
Build an evidence-provenance biomedical knowledge graph.

Inputs:
    data/processed/articles_clean.jsonl
    data/processed/chunks.jsonl
    evaluation/scientific_evidence_review.json

Outputs:
    data/knowledge_graph/biomedical_kg.graphml
    data/knowledge_graph/biomedical_kg.json
    evaluation/knowledge_graph_build_report.json
"""

import json
from pathlib import Path

import networkx as nx

from src.knowledge_graph.schema import (
    GRAPH_METADATA,
    make_node_id,
)


ROOT = Path(__file__).resolve().parents[2]

ARTICLES_FILE = ROOT / "data/processed/articles_clean.jsonl"
CHUNKS_FILE = ROOT / "data/processed/chunks.jsonl"
EVIDENCE_FILE = ROOT / "evaluation/scientific_evidence_review.json"

OUTPUT_DIR = ROOT / "data/knowledge_graph"
GRAPHML_FILE = OUTPUT_DIR / "biomedical_kg.graphml"
JSON_FILE = OUTPUT_DIR / "biomedical_kg.json"
REPORT_FILE = ROOT / "evaluation/knowledge_graph_build_report.json"


def read_jsonl(path):
    """Read a JSON Lines file."""
    records = []

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            if line.strip():
                try:
                    records.append(json.loads(line))
                except json.JSONDecodeError as exc:
                    raise ValueError(
                        f"Invalid JSON in {path}, line {line_number}: {exc}"
                    ) from exc

    return records


def graph_value(value):
    """Convert values into GraphML-compatible strings."""
    if value is None:
        return ""

    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)

    if isinstance(value, bool):
        return "true" if value else "false"

    return str(value)


def add_attributes(graph, node_id, attributes):
    """Attach attributes using GraphML-compatible values."""
    graph.nodes[node_id].update(
        {
            str(key): graph_value(value)
            for key, value in attributes.items()
        }
    )


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    print("Loading project datasets...")

    articles = read_jsonl(ARTICLES_FILE)
    chunks = read_jsonl(CHUNKS_FILE)

    with EVIDENCE_FILE.open("r", encoding="utf-8") as file:
        evidence_records = json.load(file)

    if not isinstance(evidence_records, list):
        raise ValueError("Evidence input must contain a JSON list.")

    print("Articles loaded:", len(articles))
    print("Chunks loaded:", len(chunks))
    print("Evidence records loaded:", len(evidence_records))

    # Validate identifiers before building the graph.
    article_ids = [item.get("pmcid") for item in articles]
    chunk_ids = [item.get("chunk_id") for item in chunks]
    evidence_ids = [item.get("evidence_id") for item in evidence_records]

    for label, identifiers in (
        ("article", article_ids),
        ("chunk", chunk_ids),
        ("evidence", evidence_ids),
    ):
        if any(not value for value in identifiers):
            raise ValueError(f"Some {label} records have missing identifiers.")

        if len(identifiers) != len(set(identifiers)):
            raise ValueError(f"Duplicate {label} identifiers detected.")

    article_set = set(article_ids)
    chunk_set = set(chunk_ids)

    missing_articles = sorted(
        {
            item.get("pmcid")
            for item in chunks + evidence_records
            if item.get("pmcid") not in article_set
        }
    )

    missing_chunks = sorted(
        {
            item.get("chunk_id")
            for item in evidence_records
            if item.get("chunk_id") not in chunk_set
        }
    )

    if missing_articles or missing_chunks:
        raise ValueError(
            "Input references are inconsistent. "
            f"Missing articles: {len(missing_articles)}; "
            f"missing chunks: {len(missing_chunks)}."
        )

    graph = nx.MultiDiGraph()

    # Store graph-level metadata.
    graph.graph.update(
        {
            str(key): graph_value(value)
            for key, value in GRAPH_METADATA.items()
        }
    )

    # 1. Article nodes.
    print("Adding article nodes...")

    for article in articles:
        node_id = make_node_id("ARTICLE", article["pmcid"])

        graph.add_node(
            node_id,
            node_type="ARTICLE",
            pmcid=graph_value(article["pmcid"]),
            title=graph_value(article.get("title")),
            abstract=graph_value(article.get("abstract")),
        )

    # 2. Chunk nodes and Article -> Chunk relationships.
    print("Adding chunk nodes and article relationships...")

    for chunk in chunks:
        chunk_node = make_node_id("CHUNK", chunk["chunk_id"])
        article_node = make_node_id("ARTICLE", chunk["pmcid"])

        graph.add_node(chunk_node, node_type="CHUNK")

        add_attributes(
            graph,
            chunk_node,
            {
                "chunk_id": chunk.get("chunk_id"),
                "pmcid": chunk.get("pmcid"),
                "title": chunk.get("title"),
                "chunk_number": chunk.get("chunk_number"),
                "text": chunk.get("text"),
                "token_count": chunk.get("token_count"),
            },
        )

        graph.add_edge(
            article_node,
            chunk_node,
            relationship_type="HAS_CHUNK",
        )

    # 3. Evidence nodes, topic nodes, and provenance relationships.
    print("Adding evidence and topic nodes...")

    for evidence in evidence_records:
        evidence_node = make_node_id(
            "EVIDENCE", evidence["evidence_id"]
        )

        article_node = make_node_id(
            "ARTICLE", evidence["pmcid"]
        )

        chunk_node = make_node_id(
            "CHUNK", evidence["chunk_id"]
        )

        topic_name = str(evidence.get("topic") or "UNCLASSIFIED")
        topic_node = make_node_id("TOPIC", topic_name)

        if not graph.has_node(topic_node):
            graph.add_node(
                topic_node,
                node_type="TOPIC",
                topic=topic_name,
            )

        graph.add_node(
            evidence_node,
            node_type="EVIDENCE",
        )

        # Preserve the complete original evidence record.
        add_attributes(graph, evidence_node, evidence)

        graph.add_edge(
            chunk_node,
            evidence_node,
            relationship_type="HAS_EVIDENCE",
        )

        graph.add_edge(
            evidence_node,
            article_node,
            relationship_type="SUPPORTED_BY",
        )

        graph.add_edge(
            evidence_node,
            topic_node,
            relationship_type="BELONGS_TO_TOPIC",
        )

    # 4. Validate the resulting graph.
    node_counts = {}

    for _, attributes in graph.nodes(data=True):
        node_type = attributes.get("node_type", "UNKNOWN")
        node_counts[node_type] = node_counts.get(node_type, 0) + 1

    relationship_counts = {}

    for _, _, attributes in graph.edges(data=True):
        relationship = attributes.get(
            "relationship_type", "UNKNOWN"
        )
        relationship_counts[relationship] = (
            relationship_counts.get(relationship, 0) + 1
        )

    expected_nodes = (
        len(articles)
        + len(chunks)
        + len(evidence_records)
        + len(
            {
                str(item.get("topic") or "UNCLASSIFIED")
                for item in evidence_records
            }
        )
    )

    if graph.number_of_nodes() != expected_nodes:
        raise ValueError("Unexpected graph node count.")

    # 5. Export GraphML and JSON.
    print("Exporting graph files...")

    nx.write_graphml(graph, GRAPHML_FILE)

    graph_data = nx.node_link_data(graph)

    with JSON_FILE.open("w", encoding="utf-8") as file:
        json.dump(
            graph_data,
            file,
            ensure_ascii=False,
            indent=2,
        )

    # 6. Save a build report.
    report = {
        "project": GRAPH_METADATA["project"],
        "domain": GRAPH_METADATA["domain"],
        "status": "SUCCESS",
        "input_counts": {
            "articles": len(articles),
            "chunks": len(chunks),
            "evidence": len(evidence_records),
        },
        "node_counts": node_counts,
        "relationship_counts": relationship_counts,
        "total_nodes": graph.number_of_nodes(),
        "total_relationships": graph.number_of_edges(),
        "missing_article_references": len(missing_articles),
        "missing_chunk_references": len(missing_chunks),
        "outputs": [
            str(GRAPHML_FILE.relative_to(ROOT)),
            str(JSON_FILE.relative_to(ROOT)),
        ],
    }

    with REPORT_FILE.open("w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)

    print("\n===== KNOWLEDGE GRAPH BUILD REPORT =====")
    print(json.dumps(report, indent=2))
    print("\nKnowledge graph built successfully!")


if __name__ == "__main__":
    main()
