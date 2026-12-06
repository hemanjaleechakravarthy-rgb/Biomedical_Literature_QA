

# Biomedical Literature QA



## Project Overview

An AI-powered biomedical literature question-answering system using Retrieval-Augmented Generation (RAG), hybrid retrieval, reranking, and knowledge graphs.



## Selected Biomedical Domain

Type 2 Diabetes Mellitus (T2DM).



## Problem

Biomedical researchers and postgraduate students need an efficient way to retrieve and understand evidence from scientific literature while maintaining traceable references.



## Objectives

- Retrieve relevant biomedical research papers.

- Generate evidence-grounded answers.

- Identify relationships among diseases, drugs, genes, and studies.

- Provide traceable citations for generated answers.

- Evaluate retrieval quality, factual consistency, and system performance.



## Planned Architecture

- Document ingestion and preprocessing

- Biomedical embeddings

- Hybrid retrieval (BM25 and dense retrieval)

- Reciprocal Rank Fusion and reranking

- Biomedical knowledge graph

- Agentic retrieval and answer generation

- Evaluation and observability



## Project Structure

```text

Biomedical_Literature_QA/

├── config/

├── data/

│   ├── raw/

│   ├── processed/

│   └── vector_db/

├── docs/

├── evaluation/

├── logs/

├── notebooks/

├── src/

│   ├── embeddings/

│   ├── generation/

│   ├── ingestion/

│   ├── knowledge_graph/

│   ├── preprocessing/

│   └── retrieval/

└── tests/

```



## Responsible Use

This project is intended for biomedical research and education. It is not a medical diagnostic or individual treatment recommendation system.



## Project Status

Currently in the project charter, data-source and repository setup stage. Corpus collection and system implementation are pending.



## Documentation

- `docs/CHARTER.md` – Project charter

- `docs/DATA.md` – Data sources and licensing policy
