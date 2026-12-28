\# Generation Pipeline Evaluation



\## 1. Evaluation Overview



A pilot evaluation was performed using three biomedical questions related to Type 2 Diabetes Mellitus (T2DM).



The evaluation examined answer generation, extractive fallback, citation presentation, evidence sentence selection, structural validation, and latency.



\## 2. Automated Results



| Metric | Result |

|---|---:|

| Total questions | 3 |

| Extractive fallback | 3 |

| Fallback rate | 100% |

| Average latency | 49.192 seconds |

| Structural checks passed | 3/3 |

| Questions with warnings | 0 |



\## 3. Question-Level Assessment



| Question ID | Evidence Sentences | Checks |

|---|---:|---|

| GEN\_Q001 | 3 | Passed |

| GEN\_Q002 | 3 | Passed |

| GEN\_Q003 | 2 | Passed |



\## 4. Citation Presentation and Manual Assessment



\- Original numeric reference markers extracted from source articles were removed from selected evidence sentences.

\- PMC source identifiers were preserved in the generated fallback answers.

\- Whitespace around punctuation was cleaned.

\- GEN\_Q001: Direct supporting evidence found.

\- GEN\_Q002: Direct supporting evidence found.

\- GEN\_Q003: Both direct and indirect supporting evidence found.



\## 5. Limitations



1\. All three questions used extractive fallback.

2\. The local Qwen model did not produce acceptable answers under the current validation rules.

3\. Average latency remains high at 49.192 seconds.

4\. Only three pilot questions were evaluated.

5\. Automated structural and citation checks do not establish scientific correctness or citation faithfulness.

6\. Manual verification was based on retrieved passages rather than complete independent article-level review.



\## 6. Conclusion



The pilot generation pipeline produced structured evidence-based fallback answers for all three questions. All three answers passed automated structural checks without warnings.



Citation presentation was improved by removing original numeric reference markers while preserving PMC source identifiers.



Further work is required to improve generative answer quality, reduce latency, expand evaluation coverage, and strengthen sentence-level citation verification.
