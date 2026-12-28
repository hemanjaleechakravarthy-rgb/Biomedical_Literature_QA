# Biomedical Literature Question Answering Using RAG and Knowledge Graphs

An evidence-oriented biomedical literature question-answering research project focused on **Type 2 Diabetes Mellitus (T2DM)**.

The project combines document processing, dense retrieval, BM25, hybrid search, reranking, scientific evidence assessment and biomedical knowledge graph construction to support traceable literature-based answers.

## Project Navigation

| Section | Description |
|---|---|
| [Project Description](docs/PROJECT_DESCRIPTION.md) | Problem statement, objectives and architecture |
| [Naive RAG](docs/NAIVE_RAG.md) | Baseline RAG architecture and implementation status |
| [Advanced RAG](docs/ADVANCED_RAG.md) | Dense retrieval, BM25, RRF and reranking |
| [Knowledge Graph](docs/KNOWLEDGE_GRAPH.md) | Entities, relationships and evidence provenance |
| [Evaluation](docs/EVALUATION.md) | Retrieval and generation evaluation |
| [How to Run](docs/HOW_TO_RUN.md) | Setup and execution instructions |

## Project Overview

### Selected Biomedical Domain
Type 2 Diabetes Mellitus (T2DM).

### Problem Statement
Biomedical researchers and postgraduate students need an efficient way to search scientific literature and identify relevant findings while maintaining traceable evidence and scientific context.

### Objectives
- Retrieve relevant biomedical literature.
- Support evidence-grounded question answering.
- Identify relationships among biomedical entities.
- Preserve evidence provenance and source references.
- Evaluate retrieval quality and answer-generation performance.

## Current Implementation

| Component | Current status |
|---|---|
| PMC biomedical corpus collection | Completed |
| Article preprocessing | Completed |
| Text chunking | Completed |
| FAISS vector index | Built |
| Dense retrieval | Implemented |
| BM25 retrieval | Implemented |
| Hybrid retrieval using RRF | Implemented |
| Cross-encoder reranking | Implemented |
| Scientific evidence review | In progress |
| Biomedical knowledge graph | Built and validated for curated evidence |
| Biological relationship curation | Initial relationships built and validated |
| Answer generation | Implemented and experimentally evaluated |
| Complete interactive QA application | Not yet implemented |

## Corpus and Knowledge Graph

- Biomedical articles: **500**
- Text chunks: **21,885**
- Scientific evidence records: **370**
- Retrieval benchmark questions: **29**
- Latest validated knowledge graph: **22,797 nodes and 23,210 relationships**
- Curated biological relationships: **7**

The knowledge graph includes article, chunk, topic, evidence and entity nodes, with biological relationships carrying source and scientific qualification metadata.

## Architecture

1. Biomedical article collection and preprocessing.
2. Text chunking and embedding generation.
3. FAISS-based dense retrieval.
4. BM25 keyword retrieval.
5. Hybrid retrieval using Reciprocal Rank Fusion.
6. Cross-encoder reranking.
7. Evidence-aware biomedical knowledge graph.
8. Answer generation and evaluation.

## Repository Structure

```text
Biomedical_Literature_QA/
├── config/
├── data/
│   ├── raw/
│   └── knowledge_graph/
├── docs/
├── evaluation/
├── scripts/
├── src/
│   ├── generation/
│   ├── knowledge_graph/
│   └── retrieval/
├── tests/
├── .gitignore
└── README.md
```

## Responsible Use

This project is intended for biomedical research and education. It is not a medical diagnostic system and does not provide individual treatment recommendations. Scientific associations must not be interpreted as causal relationships without appropriate evidence.

## Project Status

The biomedical corpus, retrieval components and initial evidence-aware knowledge graph have been developed. Answer generation has undergone experimental evaluation. Further work includes completing the interactive question-answering workflow, integrating graph-based retrieval and validating end-to-end responses.

## Team Responsibilities

### Member 1 – Retrieval Engineer (Project Lead)
- Biomedical literature collection and licensing.
- Corpus processing and metadata.
- Embeddings and retrieval.
- BM25 and hybrid search.
- Retrieval evaluation.

### Member 2 – Agentic Engineer
- Architecture and project planning.
- Knowledge graph design and construction.
- Evidence verification.
- Answer generation.
- Agentic workflow development.

### Joint Responsibilities
- Integration and testing.
- Performance evaluation.
- Documentation and final demonstration.