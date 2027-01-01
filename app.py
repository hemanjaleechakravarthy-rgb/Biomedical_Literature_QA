
from src.retrieval.hybrid_search import HybridSearch
from src.retrieval.reranker import BiomedicalReranker
from src.generation.answer_generator import BiomedicalAnswerGenerator
from src.knowledge_graph.graph_retriever import BiomedicalGraphRetriever


def display_graph_enrichment(results):

    print("\nKNOWLEDGE GRAPH ENRICHMENT")
    print("=" * 65)

    total_matches = 0

    for number, item in enumerate(results, start=1):

        graph_data = item.get("graph_enrichment", {})
        evidence_records = graph_data.get("evidence_records", [])

        total_matches += len(evidence_records)

        print(f"\nRetrieved Chunk {number}")
        print("Chunk ID:", item.get("chunk_id", "Not available"))
        print("Matched Graph Evidence:", len(evidence_records))
        print("Topics:", ", ".join(graph_data.get("topics", [])) or "None")

        if evidence_records:

            for evidence in evidence_records:

                print("\n  Evidence ID:", evidence.get("evidence_id"))
                print("  Topic:", evidence.get("topic"))
                print(
                    "  Scientific Review:",
                    evidence.get("scientific_review_status")
                )
                print(
                    "  Source Verification:",
                    evidence.get("source_verification_status")
                )
                print(
                    "  Evidence Status:",
                    evidence.get("evidence_status")
                )
                print(
                    "  Trusted for Generation:",
                    "YES" if evidence in graph_data.get(
                        "trusted_evidence_records", []
                    ) else "NO"
                )

        else:
            print("  No matching graph evidence found.")

    print("\nTotal matched graph evidence records:", total_matches)
    print("=" * 65)


def main():

    print("\n" + "=" * 65)
    print(" BIOMEDICAL LITERATURE QUESTION ANSWERING SYSTEM")
    print(" RAG + CROSS-ENCODER RERANKING + KNOWLEDGE GRAPH")
    print(" Type 2 Diabetes Mellitus")
    print("=" * 65)

    print("\nSelect retrieval mode:")
    print("1. Hybrid RAG (Dense + BM25 + RRF)")
    print("2. Reranked RAG (Hybrid + Cross-Encoder)")

    mode = input("\nEnter choice (1 or 2): ").strip()

    if mode not in {"1", "2"}:
        print("Invalid selection. Please restart and select 1 or 2.")
        return

    retriever = None

    try:

        if mode == "1":

            print("\nInitializing hybrid retrieval system...")
            retriever = HybridSearch()
            print("Hybrid retrieval system loaded successfully.")

        else:

            print("\nInitializing cross-encoder reranking system...")
            retriever = BiomedicalReranker()
            print("Hybrid retrieval + cross-encoder loaded successfully.")

    except Exception as error:

        print("\nERROR: Could not initialize retrieval.")
        print(error)
        return

    # Initialize Knowledge Graph enrichment.

    graph_retriever = None

    try:

        print("\nLoading Knowledge Graph...")
        graph_retriever = BiomedicalGraphRetriever()

        print("Knowledge Graph loaded successfully.")

        statistics = graph_retriever.get_statistics()

        print("Graph nodes:", statistics["graph_nodes"])
        print("Graph edges:", statistics["graph_edges"])
        print("Evidence records:", statistics["evidence_records"])
        print("Chunks with evidence:", statistics["chunks_with_evidence"])

    except Exception as error:

        print("\nWARNING: Knowledge Graph could not be loaded.")
        print("RAG retrieval will continue without graph enrichment.")
        print("Reason:", error)

    # Initialize answer generator.

    print("\nInitializing local Qwen answer generator...")

    generator = None

    try:

        generator = BiomedicalAnswerGenerator()
        print("Qwen answer generator loaded successfully.")

    except Exception as error:

        print("\nWARNING: Qwen could not be loaded.")
        print("The system will use its extractive evidence fallback.")
        print("Reason:", error)

    print("\nSystem is ready.")
    print("Enter a biomedical question or type 'exit' to quit.")

    while True:

        print("\n" + "-" * 65)

        question = input("\nYour question: ").strip()

        if question.lower() in {"exit", "quit"}:

            print("\nThank you for using Biomedical Literature QA.")
            break

        if not question:

            print("Please enter a valid question.")
            continue

        try:

            print("\nSearching biomedical literature...")

            if mode == "1":

                results = retriever.search(
                    question,
                    top_k=20
                )[:5]

            else:

                results = retriever.search(
                    question,
                    top_k=5,
                    retrieval_k=20
                )

            if not results:

                print("No relevant evidence was retrieved.")
                continue

            # Preserve the original RAG retrieval results.
            original_results = results

            # Attach graph metadata without changing original passages.
            if graph_retriever is not None:

                results = graph_retriever.enrich(original_results)

                display_graph_enrichment(results)

            print("\nTOP RETRIEVED EVIDENCE")
            print("=" * 65)

            for number, item in enumerate(results, start=1):

                print(f"\nEvidence {number}")
                print("PMCID:", item.get("pmcid", "Not available"))
                print("Chunk ID:", item.get("chunk_id", "Not available"))
                print("RRF Score:", round(item.get("rrf_score", 0), 5))

                if mode == "2":

                    print(
                        "Cross-Encoder Score:",
                        round(item.get("reranker_score", 0), 5)
                    )

                print("Title:", item.get("title", "Not available"))
                print("Passage:", item.get("text", "")[:700])

            print("\n" + "=" * 65)
            print("GENERATING ANSWER")
            print("=" * 65)

            # Only original retrieved RAG passages are passed to generation.
            if generator is not None:

                response = generator.generate(
                    query=question,
                    evidence=original_results
                )

                answer = response["answer"]
                citations = response["citations"]
                method = response["generation_method"]

            else:

                answer, citations = (
                    BiomedicalAnswerGenerator.extractive_answer(
                        original_results,
                        question
                    )
                )

                method = "EXTRACTIVE_FALLBACK"

            print("\nANSWER:\n")
            print(answer)

            print("\nSOURCE CITATIONS:")

            if citations:

                for citation in citations:
                    print("-", citation)

            else:

                print("No verified citations available.")

            print("\nGeneration method:", method)

        except Exception as error:

            print("\nAn error occurred while processing the question:")
            print(error)
            print("You can try another question.")

    print("\nApplication closed.")


if __name__ == "__main__":
    main()
