

from src.embedding_service import EmbeddingService
from src.prompt_builder import (
    SYSTEM_PROMPT,
    build_user_prompt,
)
from src.retriever import retrieve_relevant_chunks


def main() -> None:


    question = (
        "What can cause a loss of hydraulic pressure?"
    )

    embedding_service = EmbeddingService()

    try:
        results = retrieve_relevant_chunks(
            query=question,
            embedding_service=embedding_service,
            selected_system="Hydraulic System",
            top_k=3,
        )

        user_prompt = build_user_prompt(
            question=question,
            retrieval_results=results,
        )

        print("\n" + "=" * 70)
        print("SYSTEM PROMPT")
        print("=" * 70)
        print(SYSTEM_PROMPT)

        print("\n" + "=" * 70)
        print("USER PROMPT")
        print("=" * 70)
        print(user_prompt)

    finally:
        embedding_service.close()


if __name__ == "__main__":
    main()