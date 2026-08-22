

from src.embedding_service import (
    EmbeddingService,
)

from src.manual_retriever import (
    retrieve_relevant_manual_chunks,
)


# Terminalde gösterilecek maksimum sonuç sayısı.
TOP_K = 5


# Şimdilik herhangi bir filtre kullanmıyoruz.
MANUAL_TYPE_FILTER: str | None = None
ATA_CHAPTER_FILTER: str | None = None
SYSTEM_FILTER: str | None = None


def create_page_label(
    page_start: int | None,
    page_end: int | None,
) -> str:


    if page_start is None:
        return "Belirtilmemiş"

    if (
        page_end is None
        or page_end == page_start
    ):
        return str(page_start)

    return (
        f"{page_start}-{page_end}"
    )


def main() -> None:


    question = input(
        "Manuel hakkında sorunuzu yazın: "
    ).strip()

    if not question:
        print(
            "Soru boş bırakılamaz."
        )
        return

    embedding_service: (
        EmbeddingService | None
    ) = None

    try:
        embedding_service = (
            EmbeddingService()
        )

        results = (
            retrieve_relevant_manual_chunks(
                query=question,
                embedding_service=(
                    embedding_service
                ),
                manual_type=(
                    MANUAL_TYPE_FILTER
                ),
                ata_chapter=(
                    ATA_CHAPTER_FILTER
                ),
                system_name=(
                    SYSTEM_FILTER
                ),
                top_k=TOP_K,
                minimum_score=None,
            )
        )

        if not results:
            print(
                "Soruya uygun manuel "
                "parçası bulunamadı."
            )
            return

        print()
        print("=" * 72)

        print(
            f"Soru: {question}"
        )

        print(
            f"Bulunan sonuç sayısı: "
            f"{len(results)}"
        )

        print("=" * 72)

        for index, result in enumerate(
            results,
            start=1,
        ):
            page_label = (
                create_page_label(
                    result.page_start,
                    result.page_end,
                )
            )

            print()
            print("-" * 72)

            print(
                f"Sonuç: {index}"
            )

            print(
                f"Semantik skor: "
                f"{result.semantic_score:.4f}"
            )

            print(
                f"Anahtar kelime skoru: "
                f"{result.keyword_score:.4f}"
            )

            print(
                f"Gürültü cezası: "
                f"{result.noise_penalty:.4f}"
            )

            print(
                f"Nihai hibrit skor: "
                f"{result.final_score:.4f}"
            )

            print(
                f"Manuel: "
                f"{result.file_name}"
            )

            print(
                f"Yol: "
                f"{result.relative_path}"
            )

            print(
                f"Manuel türü: "
                f"{result.manual_type}"
            )

            print(
                f"Uçak modeli: "
                f"{result.aircraft_model}"
            )

            print(
                f"Revizyon: "
                f"{result.revision}"
            )

            print(
                f"PDF sayfası: "
                f"{page_label}"
            )

            print(
                f"Chunk sırası: "
                f"{result.chunk_index}"
            )

            print(
                f"ATA chapter: "
                f"{result.ata_chapter}"
            )

            print(
                f"ATA kodu: "
                f"{result.ata_code}"
            )

            print(
                f"Sistem: "
                f"{result.system_name}"
            )

            print(
                f"Bölüm türü: "
                f"{result.section_type}"
            )

            print(
                f"Bölüm başlığı: "
                f"{result.section_title}"
            )

            print(
                f"Kelime sayısı: "
                f"{result.word_count}"
            )

            print()
            print("Metin:")

            print(
                result.chunk_text
            )

    except Exception as error:
        print()
        print(
            "Test sırasında hata oluştu:"
        )

        print(
            f"{type(error).__name__}: "
            f"{error}"
        )

        # Terminalde tam hata konumunu
        # görebilmek için hatayı tekrar yükseltir.
        raise

    finally:
        if embedding_service is not None:
            embedding_service.close()


if __name__ == "__main__":
    main()