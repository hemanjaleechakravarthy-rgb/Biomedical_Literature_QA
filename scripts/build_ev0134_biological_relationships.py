
import json
import networkx as nx
from pathlib import Path
from datetime import datetime, timezone

BASE = Path("data/knowledge_graph")
REPORT_DIR = Path("evaluation")

SOURCE_GRAPH = BASE / "biomedical_kg_with_biological_relations.graphml"
OUTPUT_GRAPH = BASE / "biomedical_kg_with_ev0134.graphml"
OUTPUT_JSON = BASE / "biomedical_kg_with_ev0134.json"
REPORT_FILE = REPORT_DIR / "ev0134_biological_relationship_curation_report.json"

EVIDENCE_FILE = Path("evaluation/scientific_evidence_review.json")

G = nx.read_graphml(SOURCE_GRAPH)

# --------------------------------------------------
# 1. Verify source evidence record
# --------------------------------------------------

with open(EVIDENCE_FILE, "r", encoding="utf-8") as f:
    evidence_data = json.load(f)

if isinstance(evidence_data, list):
    evidence_records = evidence_data
else:
    evidence_records = next(
        value for value in evidence_data.values()
        if isinstance(value, list)
        and any(
            isinstance(item, dict)
            and item.get("evidence_id") == "EV_0134"
            for item in value
        )
    )

evidence = next(
    item for item in evidence_records
    if item.get("evidence_id") == "EV_0134"
)

if evidence.get("scientific_review_status") != "SCIENTIFICALLY_REVIEWED":
    raise ValueError("EV_0134 scientific review status mismatch.")

if evidence.get("scientific_decision") != "RETAIN_QA_CANDIDATE":
    raise ValueError("EV_0134 decision mismatch.")

if evidence.get("qa_suitability") != (
    "CANDIDATE_PENDING_QUESTION_AND_ANSWER_VALIDATION"
):
    raise ValueError("EV_0134 QA suitability mismatch.")

if evidence.get("source_verification_status") != (
    "SOURCE_CONTEXT_VERIFIED_PENDING_SCIENTIFIC_REVIEW"
):
    raise ValueError("EV_0134 source verification status mismatch.")

# --------------------------------------------------
# 2. Define metabolite entities
# --------------------------------------------------

metabolites = {
    "ENTITY:Tryptophan": "Tryptophan",
    "ENTITY:Kynurenic Acid": "Kynurenic Acid",
    "ENTITY:Taurine": "Taurine",
    "ENTITY:Tiglylglycine": "Tiglylglycine",
}

for node_id, name in metabolites.items():
    if node_id not in G:
        G.add_node(
            node_id,
            node_type="ENTITY",
            entity_name=name,
            entity_type="OTHER",
            entity_subtype="METABOLITE",
            extraction_method="MANUAL_SOURCE_CONTEXT_CURATION",
            scientific_validation="NOT_CLAIMED",
        )

target = "ENTITY:Diabetic Kidney Disease"

if target not in G:
    raise ValueError("Diabetic Kidney Disease node is missing.")

# --------------------------------------------------
# 3. Source findings and scientific qualifiers
# --------------------------------------------------

common_attributes = {
    "relationship_type": "ASSOCIATED_WITH",
    "evidence_id": "EV_0134",
    "pmcid": "PMC10294783",
    "chunk_id": "PMC10294783_chunk_0025",
    "study_classification": "PRIMARY_CROSS_SECTIONAL_METABOLOMICS_STUDY",
    "study_design": "CROSS_SECTIONAL",
    "scientific_review_status": evidence["scientific_review_status"],
    "scientific_decision": evidence["scientific_decision"],
    "qa_suitability": evidence["qa_suitability"],
    "source_verification_status": evidence["source_verification_status"],
    "source_verification_method": evidence["source_verification_method"],
    "source_context_verified": evidence["source_context_verified"],
    "causal_relationship_claimed": False,
    "clinical_validation_claimed": False,
    "scientific_limitation": (
        "Cross-sectional findings cannot establish causality. "
        "These metabolites are exploratory discriminatory findings, "
        "not clinically validated diagnostic biomarkers. "
        "Further longitudinal and targeted metabolomics studies are needed."
    ),
    "curation_method": "MANUAL_ARTICLE_RESULTS_AND_DISCUSSION_REVIEW",
}

# --------------------------------------------------
# 4. Curate only findings attributed to this study
# --------------------------------------------------

findings = [
    {
        "source": "ENTITY:Tryptophan",
        "target": target,
        "sample_compartment": "NOT_SPECIFIED",
        "finding": "DISCRIMINATORY_METABOLITE",
        "source_sentence": (
            "The metabolites found in our study (tryptophan, "
            "kynurenic acid, taurine, and tiglylglycine) allowed "
            "for discrimination between healthy controls and DKD "
            "patients, as well as between all stages of DKD."
        ),
    },
    {
        "source": "ENTITY:Kynurenic Acid",
        "target": target,
        "sample_compartment": "NOT_SPECIFIED",
        "finding": "DISCRIMINATORY_METABOLITE",
        "source_sentence": (
            "The metabolites found in our study (tryptophan, "
            "kynurenic acid, taurine, and tiglylglycine) allowed "
            "for discrimination between healthy controls and DKD "
            "patients, as well as between all stages of DKD."
        ),
    },
    {
        "source": "ENTITY:Taurine",
        "target": target,
        "sample_compartment": "PLASMA",
        "finding": "DIFFERENTIAL_LEVELS",
        "source_sentence": (
            "The findings of our study revealed a decreased level "
            "of taurine in plasma in normoalbuminuric type 2 DM "
            "patients compared with healthy controls but a higher "
            "level of taurine in the P1 subgroup compared to the P3 subgroup."
        ),
    },
    {
        "source": "ENTITY:Tiglylglycine",
        "target": target,
        "sample_compartment": "SERUM",
        "finding": "INCREASING_CONCENTRATION_ACROSS_SUBGROUPS",
        "source_sentence": (
            "We highlight the presence of tiglylglycine in our "
            "samples by increasing serum concentrations in "
            "subgroups P1 to P3."
        ),
    },
]

for finding in findings:
    source = finding["source"]

    if source not in G:
        raise ValueError(f"Missing metabolite entity: {source}")

    attrs = {
        **common_attributes,
        "source_sentence": finding["source_sentence"],
        "sample_compartment": finding["sample_compartment"],
        "finding_type": finding["finding"],
    }

    if G.has_edge(source, target):
        existing = G.get_edge_data(source, target)

        if existing.get("evidence_id") == "EV_0134":
            raise ValueError(
                f"EV_0134 relationship already exists: {source}"
            )

        raise ValueError(
            f"Existing relationship needs manual review: {source} -> {target}"
        )

    G.add_edge(source, target, **attrs)

# --------------------------------------------------
# 5. Export graph
# --------------------------------------------------

BASE.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

nx.write_graphml(G, OUTPUT_GRAPH)

with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
    json.dump(
        nx.node_link_data(G),
        f,
        indent=2,
        ensure_ascii=False,
    )

# --------------------------------------------------
# 6. Generate curation report
# --------------------------------------------------

ev0134_edges = [
    {
        "source": s,
        "relationship": attrs.get("relationship_type"),
        "target": t,
        "finding_type": attrs.get("finding_type"),
        "sample_compartment": attrs.get("sample_compartment"),
    }
    for s, t, attrs in G.edges(data=True)
    if attrs.get("evidence_id") == "EV_0134"
]

report = {
    "project": "Biomedical Literature Question Answering",
    "domain": "Type 2 Diabetes Mellitus",
    "source_evidence_id": "EV_0134",
    "source_pmcid": "PMC10294783",
    "curation_timestamp_utc": datetime.now(timezone.utc).isoformat(),
    "total_nodes": G.number_of_nodes(),
    "total_relationships": G.number_of_edges(),
    "ev0134_relationship_count": len(ev0134_edges),
    "curated_relationships": ev0134_edges,
    "causality_claimed": False,
    "clinical_validation_claimed": False,
    "source_verification_status": evidence["source_verification_status"],
    "limitations": common_attributes["scientific_limitation"],
}

with open(REPORT_FILE, "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print("EV_0134 BIOLOGICAL RELATIONSHIPS BUILT")
print("Nodes:", G.number_of_nodes())
print("Relationships:", G.number_of_edges())
print("EV_0134 relationships:", len(ev0134_edges))

print("\nCreated files:")
print(OUTPUT_GRAPH)
print(OUTPUT_JSON)
print(REPORT_FILE)
