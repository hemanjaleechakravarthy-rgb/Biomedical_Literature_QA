# Project Description

## Project Title
Biomedical Literature Question Answering Using Retrieval-Augmented Generation and Knowledge Graphs

## 1. Overview
This project explores an evidence-supported question-answering system for biomedical research literature, focusing on Type 2 Diabetes Mellitus (T2DM).

The system processes biomedical articles, retrieves relevant passages, uses a knowledge graph to represent biomedical entities and relationships, and supports answer generation with source evidence.

## 2. Problem Statement
Biomedical researchers must search large volumes of scientific publications to identify findings about genes, biomarkers, biological mechanisms, drugs, and treatments. Keyword search alone may return many documents without directly supporting a specific research question.

The project investigates how retrieval-augmented generation and knowledge graphs can help organise and retrieve relevant evidence from biomedical literature.

## 3. Objectives
- Build a curated T2DM biomedical literature corpus.
- Clean and divide article text into retrieval-ready chunks.
- Implement dense, BM25, and hybrid retrieval approaches.
- Apply reciprocal-rank fusion and cross-encoder reranking.
- Extract biomedical entities and construct a knowledge graph.
- Explore evidence-supported answer generation.
- Evaluate retrieval and generation components.

## 4. Dataset
The corpus is based on a curated collection of 500 research articles from the PubMed Central Open Access Subset. Article licensing and source metadata must be respected when using or redistributing the source material.

The processed corpus includes article-level records and text chunks. The current processed corpus contains approximately 21,885 chunks.

## 5. System Components
1. Corpus preparation and preprocessing.
2. Text chunking.
3. Dense semantic retrieval.
4. BM25 lexical retrieval.
5. Hybrid retrieval and reciprocal-rank fusion.
6. Cross-encoder reranking.
7. Biomedical entity extraction.
8. Knowledge graph construction.
9. Evidence-supported answer generation.
10. Evaluation and audit reports.

## 6. Technology
The project uses Python and open-source libraries for text processing, retrieval, graph construction, and evaluation. The implementation is organised into the `src`, `scripts`, `data`, `evaluation`, and `docs` directories.

## 7. Current Scope and Limitations
The repository contains implemented retrieval and knowledge-graph components, evaluation scripts, and a limited generation pilot. It should not yet be described as a fully deployed interactive biomedical QA application.

The knowledge graph represents extracted and curated information; its edges should not automatically be interpreted as proven biological causation. Generated answers require verification against the cited source evidence.

## 8. Expected Outcome
The project provides an experimental framework for retrieving and organising biomedical evidence and studying how retrieval methods and knowledge graphs can support biomedical question answering.
