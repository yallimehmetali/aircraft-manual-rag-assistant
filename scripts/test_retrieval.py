

from src.embedding_service import EmbeddingService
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

        if not results:
            print("İlgili doküman parçası bulunamadı.")
            return

        print(f"Soru: {question}")
        print(
            f"Bulunan sonuç sayısı: {len(results)}"
        )

        for index, result in enumerate(
            results,
            start=1,
        ):
            print("\n" + "=" * 60)
            print(f"Sonuç: {index}")
            print(
                f"Benzerlik skoru: "
                f"{result.similarity_score:.4f}"
            )
            print(
                f"Doküman: {result.document_name}"
            )
            print(
                f"Sistem: {result.system_name}"
            )
            print(
                f"Sayfa: {result.page_number}"
            )
            print(
                f"Metin: {result.chunk_text}"
            )

    finally:
        embedding_service.close()


if __name__ == "__main__":
    main()