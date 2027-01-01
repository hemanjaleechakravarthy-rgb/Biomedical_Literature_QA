# Biomedical Literature Question Answering Using RAG and Knowledge Graphs

An evidence-oriented biomedical literature question-answering research project focused on **Type 2 Diabetes Mellitus (T2DM)**.

The project combines biomedical document processing, dense retrieval, BM25, hybrid search, cross-encoder reranking, scientific evidence assessment, answer generation and biomedical knowledge graph construction to support traceable literature-based answers.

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
| Cross-encoder reranking | Implemented and tested |
| Scientific evidence review | Partially completed; remaining records pending review |
| Biomedical knowledge graph | Built and structurally validated |
| Biological relationship curation | Initial relationships built and validated |
| Local Qwen answer generation | Implemented and experimentally evaluated |
| Extractive evidence fallback | Implemented |
| Command-line QA application | Implemented and tested in both retrieval modes |
| Knowledge Graph metadata enrichment | Implemented in retrieval-result display |
| Graph-guided answer generation | Not implemented |
| Graphical web interface | Not implemented |

## Corpus and Knowledge Graph

- Biomedical articles: **500**
- Text chunks: **21,885**
- Scientific evidence records: **370**
- Retrieval benchmark questions: **29**
- Latest validated knowledge graph: **22,797 nodes and 23,211 edges**
- Curated biological relationships: **7**

The knowledge graph includes article, chunk, topic, evidence and entity nodes. Biological relationships carry source and scientific qualification metadata.

The active graph audit passed **11 out of 11 checks**, with zero errors and one documented warning concerning rejected evidence records whose original unverified source metadata was preserved.

## Architecture

1. Biomedical article collection and preprocessing.
2. Text chunking and embedding generation.
3. FAISS-based dense retrieval.
4. BM25 keyword retrieval.
5. Hybrid retrieval using Reciprocal Rank Fusion.
6. Cross-encoder reranking.
7. Knowledge Graph enrichment using exact chunk-ID matching.
8. Display of supplementary graph evidence metadata and topics.
9. Answer generation using original retrieved passages, citation validation and extractive fallback.
10. Retrieval and generation evaluation.

**Important:** The Knowledge Graph is integrated with the application's retrieval-result display. Matching graph metadata is attached to retrieved chunks using exact `chunk_id` values. However, graph metadata is not independently passed to the answer generator. The generator continues to use the original retrieved passages. Therefore, this implementation does not yet perform graph-guided answer generation or graph-based reasoning.

## Application Demonstration

The project includes a command-line application that supports two retrieval configurations:

**Mode 1 – Hybrid RAG**
- Dense retrieval
- BM25 keyword retrieval
- Reciprocal Rank Fusion
- Top-five evidence display
- Knowledge Graph metadata enrichment

**Mode 2 – Reranked RAG**
- Hybrid retrieval
- Cross-encoder reranking
- Top-five reranked evidence display
- Knowledge Graph metadata enrichment

Both modes display retrieved passages, PMCIDs, chunk identifiers, scores, supplementary graph evidence metadata and topics, answers and source citations.

### Run the application

Activate the project virtual environment, navigate to the repository root and execute:

```bash
python app.py
```

Select one of the available modes:

```text
1. Hybrid RAG (Dense + BM25 + RRF)
2. Reranked RAG (Hybrid + Cross-Encoder)
```

Enter a biomedical question, for example:

```text
What are the major mechanisms contributing to insulin resistance in type 2 diabetes?
```

Type `exit` to close the application.

### Answer-generation limitation

The local Qwen model is implemented and loads successfully. However, experimental evaluation showed that generated responses did not consistently satisfy the answer-validation requirements. The system therefore uses its extractive evidence fallback when generated answers fail validation.

The fallback behaviour is retained to avoid presenting insufficiently validated generated answers as reliable biomedical conclusions.

## Evaluation

The retrieval benchmark evaluated 29 questions.

| Retrieval method | Recall@10 |
|---|---:|
| Dense retrieval | 0.6724 |
| BM25 | 0.6724 |
| Hybrid RRF | 0.7586 |
| Hybrid + Cross-Encoder | 0.7672 |

The hybrid reranked configuration achieved the highest Recall@10 in this benchmark.

Generation evaluation also identified limitations involving answer completeness, citation validation and scientific claim support. Automated citation consistency does not independently establish scientific correctness.

For detailed results and limitations, see [Evaluation](docs/EVALUATION.md).

## Repository Structure

```text
Biomedical_Literature_QA/
├── config/
├── data/
│   ├── raw/
│   ├── processed/
│   ├── vector_db/
│   └── knowledge_graph/
├── docs/
├── evaluation/
├── scripts/
├── src/
│   ├── generation/
│   ├── knowledge_graph/
│   └── retrieval/
├── tests/
├── app.py
├── .gitignore
└── README.md
```

## Responsible Use

This project is intended for biomedical research and education. It is not a medical diagnostic system and does not provide individual treatment recommendations.

Scientific associations must not be interpreted as causal relationships without appropriate supporting evidence. Experimental findings and exploratory biomarkers should not be presented as clinically validated conclusions.

## Project Status and Future Work

The biomedical corpus, preprocessing pipeline, hybrid retrieval, cross-encoder reranking, command-line QA application and initial evidence-aware knowledge graph have been developed and tested.

Knowledge Graph metadata enrichment is integrated into the retrieval-result display. Current experimental results demonstrate functioning retrieval and supplementary evidence display. Answer generation still requires improvements in completeness and scientific claim validation.

Further work includes:

- Improving local answer generation and validation.
- Developing deeper graph-based retrieval and graph-guided reasoning.
- Expanding scientific evidence review and source verification.
- Improving answer completeness and scientific claim validation.
- Developing a graphical user interface.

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