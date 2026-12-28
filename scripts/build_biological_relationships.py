
import json
import networkx as nx
from pathlib import Path
from datetime import datetime, timezone

BASE = Path("data/knowledge_graph")
REPORT_DIR = Path("evaluation")

SOURCE_GRAPH = BASE / "biomedical_kg_with_entities.graphml"
OUTPUT_GRAPH = BASE / "biomedical_kg_with_biological_relations.graphml"
OUTPUT_JSON = BASE / "biomedical_kg_with_biological_relations.json"
REPORT_FILE = REPORT_DIR / "biological_relationship_curation_report.json"

G = nx.read_graphml(SOURCE_GRAPH)

# --------------------------------------------------
# 1. Add the two tissue entities without duplicates
# --------------------------------------------------

tissues = {
    "ENTITY:Adipose Tissue": {
        "node_type": "ENTITY",
        "entity_name": "Adipose Tissue",
        "entity_type": "ORGAN",
        "extraction_method": "CURATED_LEXICON_MATCH",
        "scientific_validation": "NOT_CLAIMED",
    },
    "ENTITY:Liver": {
        "node_type": "ENTITY",
        "entity_name": "Liver",
        "entity_type": "ORGAN",
        "extraction_method": "CURATED_LEXICON_MATCH",
        "scientific_validation": "NOT_CLAIMED",
    },
}

for node_id, attrs in tissues.items():
    if node_id not in G:
        G.add_node(node_id, **attrs)

# --------------------------------------------------
# 2. Define source evidence and scientific qualifiers
# --------------------------------------------------

evidence_id = "EV_0167"
pmcid = "PMC2815699"
chunk_id = "PMC2815699_chunk_0025"

source_sentence = (
    "Our findings that expression of the IGFBP2 and PPARG, "
    "genes was altered in adipose tissue further supports this notion. "
    "Additionally, PPARG also showed differential expression in the liver."
)

study_context = (
    "Integrated analysis of previously published gene-expression "
    "datasets from human and animal tissues."
)

scientific_limitation = (
    "Differential-expression findings do not establish that these genes "
    "cause T2DM. The source integrates datasets from human and animal "
    "models; findings must not be generalized as exclusively human."
)

common_attributes = {
    "relationship_type": "EXPRESSED_IN",
    "evidence_id": evidence_id,
    "pmcid": pmcid,
    "chunk_id": chunk_id,
    "source_sentence": source_sentence,
    "study_classification": "PRIMARY_GENE_EXPRESSION_STUDY",
    "study_context": study_context,
    "relationship_qualifier": "Differential expression reported in source datasets",
    "scientific_review_status": "SCIENTIFICALLY_REVIEWED",
    "scientific_decision": "RETAIN_QA_CANDIDATE",
    "qa_suitability": "CANDIDATE_PENDING_QUESTION_AND_ANSWER_VALIDATION",
    "source_verification_status": "SOURCE_CONTEXT_VERIFIED",
    "source_verification_method": "MANUAL_ARTICLE_CONTEXT_REVIEW",
    "scientific_limitation": scientific_limitation,
    "causal_relationship_claimed": False,
    "source_reference_ids": "F2;S1",
    "curation_method": "MANUAL_SOURCE_CONTEXT_REVIEW",
}

# --------------------------------------------------
# 3. Curate only the three directly supported links
# --------------------------------------------------

relationships = [
    ("ENTITY:IGFBP2", "ENTITY:Adipose Tissue"),
    ("ENTITY:PPARG", "ENTITY:Adipose Tissue"),
    ("ENTITY:PPARG", "ENTITY:Liver"),
]

for source, target in relationships:
    if source not in G:
        raise ValueError(f"Missing source entity: {source}")

    if target not in G:
        raise ValueError(f"Missing target entity: {target}")

    G.add_edge(
        source,
        target,
        **common_attributes
    )

# --------------------------------------------------
# 4. Export separate graph files
# --------------------------------------------------

BASE.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

nx.write_graphml(G, OUTPUT_GRAPH)

graph_data = nx.node_link_data(G)
with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(graph_data, f, indent=2, ensure_ascii=False)

# --------------------------------------------------
# 5. Generate curation report
# --------------------------------------------------

relation_count = sum(
    1 for _, _, attrs in G.edges(data=True)
    if attrs.get("relationship_type") == "EXPRESSED_IN"
)

report = {
    "project": "Biomedical Literature Question Answering",
    "domain": "Type 2 Diabetes Mellitus",
    "source_evidence_id": evidence_id,
    "source_pmcid": pmcid,
    "curation_timestamp_utc": datetime.now(timezone.utc).isoformat(),
    "source_graph": str(SOURCE_GRAPH),
    "output_graph": str(OUTPUT_GRAPH),
    "total_nodes": G.number_of_nodes(),
    "total_relationships": G.number_of_edges(),
    "expressed_in_relationships": relation_count,
    "curated_relationships": [
        {"source": s, "relationship": "EXPRESSED_IN", "target": t}
        for s, t in relationships
    ],
    "biological_causality_claimed": False,
    "scientific_validation_claimed": False,
    "limitations": scientific_limitation,
    "source_reference_ids": ["F2", "S1"],
}

with open(REPORT_FILE, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print("BIOLOGICAL RELATIONSHIP GRAPH BUILT")
print("Nodes:", G.number_of_nodes())
print("Relationships:", G.number_of_edges())
print("EXPRESSED_IN relationships:", relation_count)
print("\nCreated files:")
print(OUTPUT_GRAPH)
print(OUTPUT_JSON)
print(REPORT_FILE)
