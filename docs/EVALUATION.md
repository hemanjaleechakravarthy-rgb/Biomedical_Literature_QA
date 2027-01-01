# Evaluation

## 1. Overview

The project evaluates retrieval quality, knowledge-graph construction and validation, and a limited answer-generation pilot.

Each evaluation measures a different component and should be interpreted separately.

## 2. Retrieval Evaluation

The retrieval benchmark contains 29 questions evaluated against 21,885 corpus chunks.

| Method | Recall@10 | nDCG@10 |
|---|---:|---:|
| Dense retrieval | 0.6724 | 0.4599 |
| BM25 retrieval | 0.6724 | 0.4973 |
| Hybrid RRF retrieval | 0.7586 | 0.5406 |
| Hybrid + Cross-Encoder Reranking | 0.7672 | 0.5881 |

Hybrid retrieval improved Recall@10 over the individual dense and BM25 approaches.

Cross-encoder reranking further improved Recall@10 and nDCG@10 on this benchmark.

The results indicate improved retrieval and ranking performance for the evaluated questions. They do not establish general performance across all biomedical literature.

Detailed reports:

- `evaluation/retrieval_benchmark_results.json`
- `evaluation/retrieval_benchmark_per_question.csv`
- `evaluation/day6_consolidated_evaluation.json`

## 3. Knowledge Graph Evaluation

The current graph contains:

- 22,797 nodes.
- 23,211 relationships.
- 500 article nodes.
- 21,885 chunk nodes.
- 370 evidence nodes.
- 34 entity nodes.
- 8 topic nodes.

The active graph audit passed all 11 structural checks, with zero errors and one warning.

The warning concerns three rejected evidence records with missing source-verification statuses and explicitly unverified source context. Their original metadata was preserved.

Evidence review status:

- 352 pending scientific review.
- 15 scientifically reviewed.
- 3 rejected as standalone evidence.

Graph metadata enrichment is integrated into the RAG application's retrieval display through exact chunk-ID matching.

However, graph-enriched metadata is not currently passed to the answer generator. The system therefore does not yet perform graph-guided answer generation or graph-based reasoning.

Relevant reports:

- `evaluation/day7_knowledge_graph_report.json`
- `evaluation/active_context_graph_audit_report.json`
- `evaluation/knowledge_graph_build_report.json`
- `evaluation/entity_extraction_report.json`
- `evaluation/entity_graph_build_report.json`
- `evaluation/biological_relationship_curation_report.json`
- `evaluation/ev0134_biological_relationship_curation_report.json`

Structural validation does not establish that every extracted entity or relationship is scientifically correct.

## 4. Generation Pilot

A limited generation evaluation was conducted on three questions using the local Qwen2.5-0.5B-Instruct model with strict citation validation and extractive fallback.

Reported results:

- Questions evaluated: 3.
- Extractive fallback usage: 3/3 (100%).
- Average end-to-end latency: 62.792 seconds.
- Structural checks passed: 3/3.
- Questions with automated warnings: 0.
- Unsupported citation IDs in final fallback answers: 0.

Evidence sentence counts were 3, 3 and 2 across the three questions, respectively. All three final answers passed the automated structural checks.

However, none of the Qwen-generated outputs supplied an acceptable retrieved-source citation. Consequently, all three final answers were produced using the extractive fallback. The structural checks establish basic answer and citation consistency, not scientific correctness or complete evidence support.

These results should not be presented as evidence of a reliable, fully functioning generative QA system.

Latest report:

`evaluation/generation_pilot_results.json`

Earlier pilot report:

`evaluation/day5_generation_evaluation.json`

## 5. Evaluation Limitations

- The retrieval benchmark is limited to 29 questions.
- Results depend on the selected corpus and benchmark relevance labels.
- Graph validation checks structural consistency, not the scientific validity of every relationship.
- Most evidence records remain pending scientific review.
- The generation pilot is small and relies entirely on extractive fallback.
- Graph metadata enrichment does not currently influence answer generation.
- No clinical validation or medical decision-making capability is claimed.

## 6. Conclusion

The evaluation demonstrates improved retrieval performance from hybrid retrieval and cross-encoder reranking on the project's benchmark.

Knowledge-graph construction has passed its structural audit, and supplementary graph metadata enrichment is integrated into the retrieval application.

Answer generation remains experimental because the current validation pipeline relies on extractive fallback rather than accepted Qwen-generated answers.

Further scientific evidence review, generation improvements and broader evaluation are required.
