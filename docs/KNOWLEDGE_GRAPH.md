# Biomedical Knowledge Graph

## 1. Introduction
A knowledge graph represents information as entities and relationships. In this project, it is used to organise biomedical concepts extracted from T2DM research literature.

## 2. Graph Structure
The graph contains biomedical entities and typed relationships between them. Entity categories and relationship types are defined in:

`src/knowledge_graph/schema.py`

Entity extraction and graph construction components include:
- `src/knowledge_graph/entity_extractor.py`
- `src/knowledge_graph/entity_lexicon.py`
- `src/knowledge_graph/build_graph.py`
- `src/knowledge_graph/add_entities_to_graph.py`

## 3. Construction Workflow
1. Process biomedical article text.
2. Identify biomedical entity mentions.
3. Normalise entity names using the project lexicon.
4. Create graph nodes for identified entities.
5. Associate entities with source evidence.
6. Build and validate graph relationships.
7. Export graph data for inspection and further processing.

## 4. Current Graph
The validated graph version containing curated biological relationships has:
- 22,797 nodes.
- 23,210 relationships.

The final EV0134 graph artefacts are:
- `data/knowledge_graph/biomedical_kg_with_ev0134.graphml`
- `data/knowledge_graph/biomedical_kg_with_ev0134.json`

Entity extraction output:
- `data/knowledge_graph/detected_entities.json`

## 5. Evidence and Relationship Validation
Biological relationships were reviewed and curated using source evidence. The graph includes a limited set of curated biological relationships associated with the project's evidence review process.

Validation scripts include:
- `scripts/verify_entity_graph.py`
- `scripts/verify_biological_relationships.py`
- `scripts/verify_ev0134_biological_relationships.py`

## 6. Important Scientific Limitations
A relationship in a research knowledge graph does not automatically establish causation. Extracted relationships may reflect association, experimental context, or statements reported by an article.

Users should inspect the original article and evidence context before treating a graph relationship as a scientific conclusion. The graph is an experimental research resource, not a clinically validated knowledge base.
