\# Retrieval Benchmark Report



\## 1. Objective

Evaluate Dense Retrieval, BM25, Hybrid Retrieval, and

Hybrid Retrieval with Cross-Encoder Reranking for

Biomedical Literature Question Answering in the T2DM domain.



\## 2. Dataset

\- Evaluation questions: 29

\- Questions evaluated: 29

\- Questions skipped: 0

\- Corpus chunks: 21,885

\- Embedding model: all-MiniLM-L6-v2

\- Vector database: FAISS

\- Sparse retrieval: BM25

\- Hybrid fusion: Reciprocal Rank Fusion (RRF)

\- Reranker: cross-encoder/ms-marco-MiniLM-L-6-v2



\## 3. Benchmark Results



| Method | Recall@5 | Recall@10 | MRR | nDCG@5 | nDCG@10 |

|---|---:|---:|---:|---:|---:|

| Dense | 0.6379 | 0.6724 | 0.4156 | 0.4461 | 0.4599 |

| BM25 | 0.6207 | 0.6724 | 0.4751 | 0.4777 | 0.4973 |

| Hybrid | 0.6552 | 0.7586 | 0.5011 | 0.5050 | 0.5406 |

| Hybrid + Reranker | 0.6897 | 0.7672 | 0.5537 | 0.5587 | 0.5881 |



\## 4. Observations

\- Hybrid retrieval improved retrieval performance over the

&#x20; individual Dense and BM25 methods on the reported metrics.

\- Cross-Encoder Reranking improved all five reported metrics

&#x20; compared with Hybrid Retrieval.

\- Hybrid Retrieval with Cross-Encoder Reranking achieved

&#x20; the best results in this benchmark.



\## 5. Execution Details

\- Total execution time: 52.92 seconds

\- Evaluation questions skipped: 0

\- Benchmark status: Completed successfully



\## 6. Limitations

\- Results are based on 29 evaluation questions.

\- The current corpus contains 500 pilot articles and 21,885 chunks.

\- The results do not establish performance at the full target

&#x20; corpus scale of 5,000+ articles and 100,000+ chunks.

\- The evaluation set must be expanded and independently reviewed.

\- Retrieval metrics measure retrieval quality, not final answer

&#x20; correctness or citation faithfulness.



\## 7. Conclusion

Hybrid Retrieval with Cross-Encoder Reranking achieved the

strongest retrieval performance among the four tested methods.

It will be used as the preferred retrieval configuration for

the next development stage, subject to further evaluation.
