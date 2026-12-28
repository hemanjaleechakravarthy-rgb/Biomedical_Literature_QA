# Evaluation

## 1. Overview
The project evaluates retrieval quality, knowledge-graph construction, and a limited answer-generation pilot. Each evaluation measures a different component and should be interpreted separately.

## 2. Retrieval Evaluation
The current retrieval benchmark contains 29 questions.

Reported Recall@10:

| Method | Recall@10 |
|---|---:|
| Dense retrieval | 0.6724 |
| BM25 retrieval | 0.6724 |
| RRF hybrid retrieval | 0.7586 |
| Hybrid + cross-encoder reranking | 0.7672 |

The hybrid approaches achieved higher Recall@10 than either individual retrieval method on this benchmark.

Detailed reports:
- `evaluation/retrieval_benchmark_results.json`
- `evaluation/retrieval_benchmark_per_question.csv`

## 3. Knowledge-Graph Evaluation
The validated graph contains 22,797 nodes and 23,210 relationships.

Graph validation checks structural consistency between exported graph representations and verifies selected curated biological relationships.

Relevant reports:
- `evaluation/knowledge_graph_build_report.json`
- `evaluation/entity_extraction_report.json`
- `evaluation/entity_graph_build_report.json`
- `evaluation/biological_relationship_curation_report.json`
- `evaluation/ev0134_biological_relationship_curation_report.json`

Structural validation does not establish that every extracted entity or relationship is scientifically correct.

## 4. Generation Pilot
A limited generation pilot was conducted on three questions.

The current pilot reported:
- Extractive fallback usage: 100%.
- Average latency: approximately 66 seconds.

This indicates that the generation pipeline still requires improvement. These pilot results should not be presented as evidence of a reliable, fully functioning generative QA system.

Report:
`evaluation/generation_pilot_results.json`

## 5. Evaluation Limitations
- The retrieval benchmark is limited in size and scope.
- Results depend on the selected corpus and benchmark questions.
- Graph validation is not equivalent to expert validation of all biomedical facts.
- The generation pilot is small and relied on extractive fallback.
- No clinical validation or medical decision-making capability is claimed.

## 6. Conclusion
The current evaluation provides evidence of improved retrieval performance from hybrid retrieval and reranking on the project's benchmark. Knowledge-graph construction has also been validated structurally. Answer generation remains an experimental component requiring further development and evaluation.
