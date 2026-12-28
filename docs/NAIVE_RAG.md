# Naive Retrieval-Augmented Generation (RAG)

## 1. Introduction
Naive RAG is a basic retrieval-augmented generation architecture. It retrieves relevant text passages from a document collection and provides them as context to a language model.

## 2. Basic Workflow
1. Collect biomedical research articles.
2. Extract and clean article text.
3. Divide the text into smaller chunks.
4. Convert chunks into vector embeddings.
5. Store embeddings in a vector index.
6. Convert a user question into an embedding.
7. Retrieve the most similar chunks.
8. Provide the question and retrieved context to a language model.
9. Generate an answer grounded in the retrieved context.

## 3. Architecture

User Question
    -> Query Embedding
    -> Vector Similarity Search
    -> Top-K Retrieved Chunks
    -> Language Model
    -> Generated Answer

## 4. Advantages
- Simple architecture.
- Easy to understand and establish as a baseline.
- Uses external documents instead of relying only on model memory.
- Can provide source passages for answer verification.

## 5. Limitations
- Dense retrieval may miss relevant keyword-specific evidence.
- Retrieved passages may be redundant or incomplete.
- Chunk boundaries can separate important context.
- The system may generate unsupported statements.
- A basic vector search does not explicitly model relationships between biomedical entities.

## 6. Role in This Project
Naive RAG is used as a conceptual baseline for understanding the basic retrieval-and-generation workflow. The main repository focuses on more advanced retrieval experiments and knowledge-graph construction.

A separate standalone lab implementation or notebook should not be assumed to be part of this repository unless it is explicitly added.
