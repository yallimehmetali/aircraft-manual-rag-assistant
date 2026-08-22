

from src.embedding_service import EmbeddingService
from src.llm_service import LLMService
from src.prompt_builder import (
    SYSTEM_PROMPT,
    build_user_prompt,
)
from src.retriever import retrieve_relevant_chunks


def main() -> None:


    question = (
        "Hidrolik basınç kaybına hangi durumlar "
        "neden olabilir?"
    )

    embedding_service = EmbeddingService()
    llm_service = LLMService()

    try:
        print("\nİlgili doküman parçaları aranıyor...")

        retrieval_results = retrieve_relevant_chunks(
            query=question,
            embedding_service=embedding_service,
            selected_system="Hydraulic System",
            top_k=3,
        )

        if not retrieval_results:
            print(
                "Soruyla ilgili doküman parçası bulunamadı."
            )
            return

        print(
            f"Bulunan kaynak sayısı: "
            f"{len(retrieval_results)}"
        )

        user_prompt = build_user_prompt(
            question=question,
            retrieval_results=retrieval_results,
        )

        print("Yerel model cevap oluşturuyor...")

        answer = llm_service.generate_answer(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        print("\n" + "=" * 70)
        print("KULLANICI SORUSU")
        print("=" * 70)
        print(question)

        print("\n" + "=" * 70)
        print("AEROASSIST CEVABI")
        print("=" * 70)
        print(answer)

        print("\n" + "=" * 70)
        print("RETRIEVAL SONUÇLARI")
        print("=" * 70)

        for index, result in enumerate(
            retrieval_results,
            start=1,
        ):
            print(
                f"{index}. {result.document_name} "
                f"— Skor: "
                f"{result.similarity_score:.4f}"
            )

    finally:
        llm_service.close()
        embedding_service.close()


if __name__ == "__main__":
    main()