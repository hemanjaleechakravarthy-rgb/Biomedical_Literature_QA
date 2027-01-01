# Biomedical Knowledge Graph

## 1. Introduction

A knowledge graph represents information as entities and relationships. In this project, it is used to organise biomedical concepts extracted from Type 2 Diabetes Mellitus (T2DM) research literature.

The graph provides structured biomedical information and supplementary evidence metadata for the RAG application.

## 2. Graph Structure

The graph contains biomedical entities, articles, chunks, evidence records, topics and typed relationships.

Entity categories and relationship types are defined in:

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

The application uses the graph containing the EV0134 and EV0167 context updates:

`data/knowledge_graph/biomedical_kg_with_ev0134_ev0167_context.graphml`

The graph contains:

- 22,797 nodes.
- 23,211 relationships.
- 500 article nodes.
- 21,885 chunk nodes.
- 370 evidence nodes.
- 34 entity nodes.
- 8 topic nodes.

The project also retains earlier graph artefacts:

- `data/knowledge_graph/biomedical_kg_with_ev0134.graphml`
- `data/knowledge_graph/biomedical_kg_with_ev0134.json`
- `data/knowledge_graph/detected_entities.json`

## 5. Evidence and Relationship Validation

Biological relationships were reviewed and curated using source evidence.

The graph includes a limited set of curated biological relationships associated with the project's evidence review process.

Evidence records maintain scientific-review and source-verification statuses.

A source-context verification does not automatically establish scientific validity. Evidence requiring manual scientific verification must not be treated as fully validated evidence.

## 6. RAG Application Integration

The application integrates supplementary Knowledge Graph metadata through:

`src/knowledge_graph/graph_retriever.py`

The graph retriever:

1. Loads the selected GraphML file.
2. Indexes evidence records using exact source chunk IDs.
3. Matches graph evidence with retrieved RAG chunks.
4. Attaches matching evidence records and topic metadata.
5. Applies conservative eligibility checks for trusted evidence records.

The integration is used by `app.py` in both retrieval modes:

- Hybrid RAG (Dense + BM25 + RRF).
- Reranked RAG (Hybrid + Cross-Encoder).

Original retrieved passages are preserved.

**Current integration limitation:** Graph metadata is displayed as supplementary retrieval information. The answer generator receives the original RAG passages, not the graph-enriched records. Therefore, the current implementation does not perform graph-guided answer generation or graph-based reasoning.

## 7. Important Scientific Limitations

A relationship in a research knowledge graph does not automatically establish causation.

Extracted relationships may reflect association, experimental context or statements reported by an article.

Users should inspect the original article and evidence context before treating a graph relationship as a scientific conclusion.

The graph is an experimental research resource, not a clinically validated knowledge base.
