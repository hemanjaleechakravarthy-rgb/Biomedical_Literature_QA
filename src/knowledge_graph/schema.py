
"""
Knowledge Graph Schema
Project: Biomedical Literature Question Answering
Domain: Type 2 Diabetes Mellitus (T2DM)

This module defines node types, relationship types,
and evidence-handling rules.
"""

# --------------------------------------------------
# 1. NODE TYPES
# --------------------------------------------------

NODE_TYPES = {
    "ARTICLE",
    "CHUNK",
    "EVIDENCE",
    "TOPIC",
    "ENTITY",
}


# --------------------------------------------------
# 2. RELATIONSHIP TYPES
# --------------------------------------------------

RELATIONSHIP_TYPES = {
    "HAS_CHUNK",
    "HAS_EVIDENCE",
    "BELONGS_TO_TOPIC",
    "MENTIONS",
    "SUPPORTED_BY",
    "ASSOCIATED_WITH",
    "REGULATES",
    "INHIBITS",
    "ACTIVATES",
    "UPREGULATES",
    "DOWNREGULATES",
    "TREATS",
    "PARTICIPATES_IN",
    "EXPRESSED_IN",
}

# --------------------------------------------------
# 3. BIOMEDICAL ENTITY TYPES
# --------------------------------------------------

ENTITY_TYPES = {
    "DISEASE",
    "GENE",
    "PROTEIN",
    "DRUG",
    "RNA",
    "PATHWAY",
    "BIOLOGICAL_PROCESS",
    "BIOMARKER",
    "ORGAN",
    "CELL_TYPE",
    "OTHER",
}


# --------------------------------------------------
# 4. SCIENTIFIC REVIEW STATUS
# --------------------------------------------------

REVIEW_STATUSES = {
    "PENDING_SCIENTIFIC_REVIEW",
    "SCIENTIFICALLY_REVIEWED",
    "REJECTED_AS_STANDALONE",
}


# --------------------------------------------------
# 5. SCIENTIFIC DECISIONS
# --------------------------------------------------

SCIENTIFIC_DECISIONS = {
    "RETAIN_QA_CANDIDATE",
    "RETAIN_CONTEXT_ONLY",
    "REJECT_AS_STANDALONE",
}


# --------------------------------------------------
# 6. EVIDENCE CLASSIFICATIONS
# --------------------------------------------------

EVIDENCE_CLASSIFICATIONS = {
    "PRIMARY_GENE_EXPRESSION_STUDY",
    "PRIMARY_CROSS_SECTIONAL_METABOLOMICS_STUDY",
    "PRIMARY_CROSS_SECTIONAL_CLINICAL_ASSOCIATION",
    "SECONDARY_LITERATURE_ASSOCIATION",
    "BACKGROUND_IN_REVIEW_PROTOCOL",
    "CITED_ANIMAL_STUDY_FINDING",
    "CITED_PRECLINICAL_COMPONENT_EFFECTS",
    "BIBLIOMETRIC_ANALYSIS_FINDING",
    "POPULATION_LIMITED_CLINICAL_EVIDENCE",
    "UNVERIFIED_SECONDARY_LITERATURE_EXTRACTION",
}


# --------------------------------------------------
# 7. EVIDENCE HANDLING RULES
# --------------------------------------------------

def is_eligible_for_standalone_qa(record):
    """
    Only scientifically reviewed QA candidates
    are eligible for standalone QA consideration.

    This does not mean they are automatically
    validated gold-standard answers.
    """

    return (
        record.get("scientific_review_status")
        == "SCIENTIFICALLY_REVIEWED"
        and record.get("scientific_decision")
        == "RETAIN_QA_CANDIDATE"
        and record.get("qa_suitability")
        == "CANDIDATE_PENDING_QUESTION_AND_ANSWER_VALIDATION"
    )


def get_evidence_category(record):
    """
    Preserve the scientific classification
    without inventing missing classifications.
    """

    return (
        record.get("scientific_classification")
        or record.get("verified_evidence_type")
        or record.get("source_evidence_type")
        or "UNCLASSIFIED"
    )


# --------------------------------------------------
# 8. NODE ID GENERATOR
# --------------------------------------------------

def make_node_id(node_type, identifier):
    """
    Generate stable, unique graph node IDs.
    """

    if node_type not in NODE_TYPES:
        raise ValueError(f"Unknown node type: {node_type}")

    if identifier is None or not str(identifier).strip():
        raise ValueError("Node identifier cannot be empty")

    return f"{node_type}:{str(identifier).strip()}"


# --------------------------------------------------
# 9. GRAPH METADATA
# --------------------------------------------------

GRAPH_METADATA = {
    "project": "Biomedical Literature Question Answering",
    "domain": "Type 2 Diabetes Mellitus",
    "graph_schema_version": "1.0",
    "graph_type": "Evidence-Provenance Biomedical Knowledge Graph",
    "framework": "NetworkX",
    "preserve_source_provenance": True,
    "preserve_scientific_review_status": True,
}
