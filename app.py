
from src.retrieval.hybrid_search import HybridSearch
from src.generation.answer_generator import BiomedicalAnswerGenerator


def main():

    print("\n" + "=" * 65)
    print(" BIOMEDICAL LITERATURE QUESTION ANSWERING SYSTEM")
    print(" Retrieval-Augmented Generation | Type 2 Diabetes Mellitus")
    print("=" * 65)

    print("\nInitializing hybrid retrieval system...")

    try:
        retriever = HybridSearch()
        print("Hybrid retrieval system loaded successfully.")
    except Exception as error:
        print("\nERROR: Could not initialize retrieval.")
        print(error)
        return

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

            results = retriever.search(
                question,
                top_k=5
            )

            if not results:
                print("No relevant evidence was retrieved.")
                continue

            print("\nTOP RETRIEVED EVIDENCE")
            print("=" * 65)

            for number, item in enumerate(results, start=1):

                print(f"\nEvidence {number}")
                print("PMCID:", item.get("pmcid", "Not available"))
                print("Chunk ID:", item.get("chunk_id", "Not available"))
                print("RRF Score:", round(item.get("rrf_score", 0), 5))
                print("Title:", item.get("title", "Not available"))
                print("Passage:", item.get("text", "")[:700])

            print("\n" + "=" * 65)
            print("GENERATING ANSWER")
            print("=" * 65)

            if generator is not None:
                response = generator.generate(
                    query=question,
                    evidence=results
                )

                answer = response["answer"]
                citations = response["citations"]
                method = response["generation_method"]

            else:
                answer, citations = (
                    BiomedicalAnswerGenerator.extractive_answer(
                        results,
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
