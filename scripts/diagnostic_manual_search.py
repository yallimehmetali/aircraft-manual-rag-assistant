"""AeroAssist çoklu manuel retrieval sistemini ayrıntılı test eder."""

from src.embedding_service import EmbeddingService

from src.manual_retriever import (
    ManualRetrievalResult,
    retrieve_relevant_manual_chunks,
)


# Kaç aday sonucu incelemek istediğimizi belirler.
TOP_K = 10


def create_page_label(
    page_start: int | None,
    page_end: int | None,
) -> str:
    """Sayfa bilgisini okunabilir hale getirir."""

    if page_start is None:
        return "Belirtilmemiş"

    if (
        page_end is None
        or page_start == page_end
    ):
        return str(page_start)

    return f"{page_start}-{page_end}"


def create_text_preview(
    text: str,
    max_length: int = 450,
) -> str:
    """
    Chunk metninin tamamını basmak yerine
    terminalde kısa bir önizleme gösterir.
    """

    cleaned_text = " ".join(
        text.split()
    )

    if len(cleaned_text) <= max_length:
        return cleaned_text

    return (
        cleaned_text[:max_length]
        + "..."
    )


def print_result(
    index: int,
    result: ManualRetrievalResult,
) -> None:
    """Tek retrieval sonucunu ayrıntılı gösterir."""

    page_label = create_page_label(
        result.page_start,
        result.page_end,
    )

    preview = create_text_preview(
        result.chunk_text
    )

    print()
    print("-" * 80)

    print(
        f"SONUÇ {index}"
    )

    print("-" * 80)

    print(
        f"Final skor       : "
        f"{result.final_score:.4f}"
    )

    print(
        f"Semantik skor    : "
        f"{result.semantic_score:.4f}"
    )

    print(
        f"Keyword skor     : "
        f"{result.keyword_score:.4f}"
    )

    print(
        f"Gürültü cezası   : "
        f"{result.noise_penalty:.4f}"
    )

    print()

    print(
        f"Manuel           : "
        f"{result.file_name}"
    )

    print(
        f"Manuel türü      : "
        f"{result.manual_type}"
    )

    print(
        f"Yol              : "
        f"{result.relative_path}"
    )

    print(
        f"PDF sayfası      : "
        f"{page_label}"
    )

    print(
        f"Chunk sırası     : "
        f"{result.chunk_index}"
    )

    print()

    print(
        f"ATA chapter      : "
        f"{result.ata_chapter}"
    )

    print(
        f"ATA kodu         : "
        f"{result.ata_code}"
    )

    print(
        f"Sistem           : "
        f"{result.system_name}"
    )

    print(
        f"Bölüm türü       : "
        f"{result.section_type}"
    )

    print(
        f"Bölüm başlığı    : "
        f"{result.section_title}"
    )

    print()

    print("METİN ÖNİZLEME:")

    print(
        preview
    )


def print_ranking_summary(
    results: list[ManualRetrievalResult],
) -> None:
    """
    Sonuçların kısa sıralama tablosunu
    terminalde gösterir.
    """

    print()
    print()
    print("=" * 80)
    print("SIRALAMA ÖZETİ")
    print("=" * 80)

    for index, result in enumerate(
        results,
        start=1,
    ):
        page_label = create_page_label(
            result.page_start,
            result.page_end,
        )

        print(
            f"{index:>2}. "
            f"{result.final_score:.4f} | "
            f"{result.manual_type:<10} | "
            f"ATA {str(result.ata_code):<10} | "
            f"Page {page_label:<8} | "
            f"{result.file_name}"
        )


def main() -> None:
    """Terminalden soru alıp Top-K manuel adaylarını gösterir."""

    print()
    print("=" * 80)
    print("AEROASSIST DIAGNOSTIC MANUAL SEARCH")
    print("=" * 80)

    question = input(
        "\nManuel hakkında sorunuzu yazın: "
    ).strip()

    if not question:
        print(
            "Soru boş bırakılamaz."
        )
        return

    embedding_service = EmbeddingService()

    try:
        results = (
            retrieve_relevant_manual_chunks(
                query=question,
                embedding_service=(
                    embedding_service
                ),
                manual_type=None,
                ata_chapter=None,
                system_name=None,
                top_k=TOP_K,
                minimum_score=None,
            )
        )

    finally:
        embedding_service.close()

    if not results:
        print()
        print(
            "Soruya uygun herhangi bir "
            "manuel parçası bulunamadı."
        )
        return

    print()
    print("=" * 80)

    print(
        f"SORU: {question}"
    )

    print(
        f"Bulunan aday: {len(results)}"
    )

    print("=" * 80)

    for index, result in enumerate(
        results,
        start=1,
    ):
        print_result(
            index=index,
            result=result,
        )

    print_ranking_summary(
        results
    )


if __name__ == "__main__":
    main()