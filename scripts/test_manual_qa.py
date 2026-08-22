
from src.embedding_service import EmbeddingService
from src.llm_service import LLMService

from src.manual_retriever import (
    ManualRetrievalResult,
    retrieve_relevant_manual_chunks,
)

from src.prompt_builder import (
    MANUAL_SYSTEM_PROMPT,
    build_manual_user_prompt,
)


# LLM'e gönderilecek en ilgili manuel parçası sayısı.
TOP_K = 3

MINIMUM_RETRIEVAL_SCORE = 0.6143


def print_retrieval_summary(
    results: list[ManualRetrievalResult],
) -> None:


    print()
    print("=" * 72)
    print("LLM'E GÖNDERİLECEK KAYNAKLAR")
    print("=" * 72)

    for index, result in enumerate(
        results,
        start=1,
    ):
        page = (
            result.page_start
            if result.page_start is not None
            else "Belirtilmemiş"
        )

        print()
        print(
            f"[Kaynak {index}] "
            f"{result.file_name}"
        )

        print(
            f"PDF sayfası: {page}"
        )

        print(
            f"ATA kodu: {result.ata_code}"
        )

        print(
            f"Sistem: {result.system_name}"
        )

        print(
            f"Nihai hibrit skor: "
            f"{result.final_score:.4f}"
        )


def print_source_list(
    results: list[ManualRetrievalResult],
) -> None:


    print()
    print("=" * 72)
    print("KAYNAKLAR")
    print("=" * 72)

    for index, result in enumerate(
        results,
        start=1,
    ):
        page = (
            result.page_start
            if result.page_start is not None
            else "Belirtilmemiş"
        )

        print(
            f"[{index}] {result.file_name} | "
            f"PDF sayfası: {page} | "
            f"ATA: {result.ata_code} | "
            f"Skor: {result.final_score:.4f}"
        )

def count_words(text: str) -> int:


    return len(
        text.split()
    )


def clean_model_answer(
    answer: str,
) -> str:


    cleaned_answer = (
        answer
        .replace("<think>", "")
        .replace("</think>", "")
        .strip()
    )

    return cleaned_answer
def main() -> None:

    question = input(
        "Manuel hakkında sorunuzu yazın: "
    ).strip()

    if not question:
        print(
            "Soru boş bırakılamaz."
        )
        return

    print()
    print(
        "Manuel içinde ilgili bölümler aranıyor..."
    )

    embedding_service = EmbeddingService()

    try:
        retrieval_results = (
            retrieve_relevant_manual_chunks(
                query=question,
                embedding_service=(
                    embedding_service
                ),
                manual_type=None,
                ata_chapter=None,
                system_name=None,
                top_k=TOP_K,
                minimum_score=MINIMUM_RETRIEVAL_SCORE,
            )
        )

    finally:
        # Retrieval bittikten sonra embedding modeli
        # RAM'den kaldırılır.
        embedding_service.close()

    if not retrieval_results:
        print()
        print("=" * 72)
        print("AEROASSIST")
        print("=" * 72)

        print(
            "Mevcut manuel koleksiyonunda bu soruyu "
            "güvenilir şekilde cevaplamak için yeterli "
            "bilgi bulunamadı."
        )

        print(
            f"\nMinimum güven skoru: "
            f"{MINIMUM_RETRIEVAL_SCORE:.4f}"
        )

        return

    print_retrieval_summary(
        retrieval_results
    )

    user_prompt = (
        build_manual_user_prompt(
            question=question,
            retrieval_results=(
                retrieval_results
            ),
        )
    )

    print()
    print(
        "Bulunan manuel parçaları yerel "
        "chat modeline gönderiliyor..."
    )

    llm_service = LLMService()

    try:
        answer = llm_service.generate_answer(
            system_prompt=MANUAL_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        answer = clean_model_answer(
            answer
        )

        word_count = count_words(
            answer
        )

        print(
            f"\nİlk cevap kelime sayısı: "
            f"{word_count}"
        )

        if word_count < 70:
            print(
                "Cevap kısa bulundu. "
                "Modelden daha ayrıntılı açıklama isteniyor..."
            )

            expansion_prompt = (
                "/no_think\n\n"
                f"{user_prompt}\n\n"
                "Your previous answer was too short. "
                "Generate a more detailed final answer. "
                "Write between 70 and 110 words in Turkish. "
                "Explain the purpose first, then explain the two sections, "
                "and finally include other directly relevant details from "
                "the provided manual text. "
                "Do not invent information. "
                "Do not repeat sentences. "
                "Do not include reasoning. "
                "Return only the final answer."
            )

            answer = llm_service.generate_answer(
                system_prompt=MANUAL_SYSTEM_PROMPT,
                user_prompt=expansion_prompt,
            )

            answer = clean_model_answer(
                answer
            )

    finally:
        llm_service.close()

    print()
    print("=" * 72)
    print("AEROASSIST CEVABI")
    print("=" * 72)
    print()
    print(answer)

    # Model kaynakları yazmasa bile gerçek kaynakları
    # program tarafından güvenli biçimde gösteririz.
    print_source_list(
        retrieval_results
    )


if __name__ == "__main__":
    main()