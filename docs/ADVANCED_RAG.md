# Advanced RAG and Hybrid Retrieval

## 1. Introduction
Advanced RAG improves the basic retrieval pipeline through multiple retrieval methods, result fusion, reranking, and evidence-quality checks.

## 2. Retrieval Methods

### Dense Semantic Retrieval
Dense retrieval represents text as numerical embeddings. Similarity between the query embedding and document embeddings is used to retrieve semantically related passages.

Implementation:
`src/retrieval/semantic_search.py`

### BM25 Retrieval
BM25 is a lexical ranking method that scores documents based on query-term matches, term frequency, and document length.

Implementation:
`src/retrieval/bm25_search.py`

### Hybrid Retrieval
Hybrid retrieval combines dense and lexical search results. This helps retrieve passages that are semantically related as well as passages containing important exact biomedical terms.

Implementation:
`src/retrieval/hybrid_search.py`

## 3. Reciprocal Rank Fusion
Reciprocal Rank Fusion (RRF) combines ranked results from multiple retrieval systems.

A common RRF scoring expression is:

RRF(d) = sum over retrieval systems of 1 / (k + rank(d))

Here, `rank(d)` is the rank of document `d` in a retrieval result list, and `k` is a constant.

## 4. Cross-Encoder Reranking
A reranker evaluates candidate query-passage pairs and reorders retrieved passages according to their relevance.

Implementation:
`src/retrieval/reranker.py`

Reranking is applied after candidate retrieval, rather than scoring the entire corpus.

## 5. Pipeline

User Question
    -> Dense Retrieval
    -> BM25 Retrieval
    -> Hybrid Result Fusion
    -> Candidate Passages
    -> Cross-Encoder Reranking
    -> Selected Evidence
    -> Answer Generation

## 6. Benchmark Results
On the project's current 29-question retrieval benchmark, the reported Recall@10 results are:

| Retrieval method | Recall@10 |
|---|---:|
| Dense retrieval | 0.6724 |
| BM25 retrieval | 0.6724 |
| RRF hybrid retrieval | 0.7586 |
| Hybrid retrieval + reranking | 0.7672 |

These results describe the current benchmark and should not be generalised to all biomedical questions or datasets.

Detailed results are available in:
- `docs/RETRIEVAL_BENCHMARK.md`
- `evaluation/retrieval_benchmark_results.json`
- `evaluation/retrieval_benchmark_per_question.csv`

## 7. Limitations
Retrieval quality depends on corpus coverage, chunking, query wording, and benchmark composition. A high retrieval score does not by itself establish that a generated answer is medically correct.
