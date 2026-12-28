# How to Run and Inspect the Project

## Requirements
- Windows 10 or later.
- Python 3.12.
- Git.
- Project dependencies installed in a virtual environment.

## Open the Project

```cmd
cd /d C:\Users\heman\OneDrive\Desktop\Biomedical_Literature_QA
venv\Scripts\activate
```

## Project Structure
- `data/` - corpus and knowledge graph data.
- `src/retrieval/` - dense, BM25, hybrid retrieval and reranking.
- `src/knowledge_graph/` - biomedical entity extraction and graph construction.
- `src/generation/` - answer generation components.
- `scripts/` - processing and validation scripts.
- `evaluation/` - evaluation reports.
- `docs/` - documentation.

## Important Notes
The repository contains implemented retrieval, knowledge graph and evaluation components. Generation evaluation is a limited pilot. A complete interactive end-to-end QA application is not currently included. This project is not a clinically validated medical decision-support system.
