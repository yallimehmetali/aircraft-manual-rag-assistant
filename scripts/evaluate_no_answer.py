

from dataclasses import dataclass

from src.embedding_service import EmbeddingService
from src.manual_retriever import (
    retrieve_relevant_manual_chunks,
)


TOP_K = 3


@dataclass(frozen=True)
class TestQuestion:
    question: str
    should_have_answer: bool
    expected_ata: str | None = None


TEST_QUESTIONS = [

    TestQuestion(
        question=(
            "What information does Chapter 11 provide "
            "about aircraft placards and markings?"
        ),
        should_have_answer=True,
        expected_ata="11",
    ),

    TestQuestion(
        question=(
            "What is the purpose of the "
            "air conditioning system?"
        ),
        should_have_answer=True,
        expected_ata="21",
    ),

    TestQuestion(
        question=(
            "What are the main functions of "
            "the aircraft fuel system?"
        ),
        should_have_answer=True,
        expected_ata="28",
    ),

    TestQuestion(
        question=(
            "What is the purpose of the "
            "Auxiliary Power Unit?"
        ),
        should_have_answer=True,
        expected_ata="49",
    ),

    # ========================================================
    # MEVCUT MANUELLERDE CEVABI OLMAMASI GEREKEN SORULAR
    # ========================================================

    TestQuestion(
        question=(
            "How does the landing gear "
            "retraction system operate?"
        ),
        should_have_answer=False,
    ),

    TestQuestion(
        question=(
            "What is the correct tire pressure "
            "for the main landing gear?"
        ),
        should_have_answer=False,
    ),

    TestQuestion(
        question=(
            "How does the aircraft electrical "
            "generator control system operate?"
        ),
        should_have_answer=False,
    ),

    TestQuestion(
        question=(
            "What is the procedure for removing "
            "the left elevator?"
        ),
        should_have_answer=False,
    ),

    TestQuestion(
        question=(
            "What are the torque values for "
            "installing the nose landing gear?"
        ),
        should_have_answer=False,
    ),

    TestQuestion(
        question=(
            "How is the weather radar antenna "
            "removed from the aircraft?"
        ),
        should_have_answer=False,
    ),
]


def main() -> None:
    print()
    print("=" * 80)
    print("AEROASSIST NO-ANSWER EVALUATION")
    print("=" * 80)

    embedding_service = EmbeddingService()

    answerable_scores: list[float] = []
    unanswerable_scores: list[float] = []

    try:
        for index, test in enumerate(
            TEST_QUESTIONS,
            start=1,
        ):
            print()
            print("-" * 80)

            print(
                f"TEST {index}/{len(TEST_QUESTIONS)}"
            )

            print(
                f"Soru: {test.question}"
            )

            print(
                "Beklenen: "
                + (
                    "CEVAP VAR"
                    if test.should_have_answer
                    else "CEVAP YOK"
                )
            )

            results = (
                retrieve_relevant_manual_chunks(
                    query=test.question,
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

            if not results:
                print(
                    "Retrieval sonucu bulunamadı."
                )

                if not test.should_have_answer:
                    unanswerable_scores.append(
                        0.0
                    )

                continue

            top_result = results[0]

            top_score = (
                top_result.final_score
            )

            print()
            print(
                f"Top-1 skor : "
                f"{top_score:.4f}"
            )

            print(
                f"PDF        : "
                f"{top_result.file_name}"
            )

            print(
                f"ATA        : "
                f"{top_result.ata_code}"
            )

            print(
                f"Sayfa      : "
                f"{top_result.page_start}"
            )

            if test.should_have_answer:
                answerable_scores.append(
                    top_score
                )

                ata_correct = (
                    top_result.ata_chapter
                    == test.expected_ata
                )

                print(
                    "ATA kontrol : "
                    + (
                        "PASS"
                        if ata_correct
                        else "FAIL"
                    )
                )

            else:
                unanswerable_scores.append(
                    top_score
                )

    finally:
        embedding_service.close()

    print()
    print()
    print("=" * 80)
    print("SKOR ANALİZİ")
    print("=" * 80)

    if answerable_scores:
        minimum_answerable = min(
            answerable_scores
        )

        average_answerable = (
            sum(answerable_scores)
            / len(answerable_scores)
        )

        print(
            f"Cevabı olan en düşük skor : "
            f"{minimum_answerable:.4f}"
        )

        print(
            f"Cevabı olan ortalama      : "
            f"{average_answerable:.4f}"
        )

    else:
        minimum_answerable = None

    if unanswerable_scores:
        maximum_unanswerable = max(
            unanswerable_scores
        )

        average_unanswerable = (
            sum(unanswerable_scores)
            / len(unanswerable_scores)
        )

        print(
            f"Cevabı olmayan en yüksek  : "
            f"{maximum_unanswerable:.4f}"
        )

        print(
            f"Cevabı olmayan ortalama   : "
            f"{average_unanswerable:.4f}"
        )

    else:
        maximum_unanswerable = None

    print()

    if (
        minimum_answerable is not None
        and maximum_unanswerable is not None
    ):
        gap = (
            minimum_answerable
            - maximum_unanswerable
        )

        print(
            f"Skor ayrımı (gap)          : "
            f"{gap:.4f}"
        )

        if gap > 0:
            suggested_threshold = (
                minimum_answerable
                + maximum_unanswerable
            ) / 2

            print()
            print(
                "Önerilen başlangıç threshold:"
            )

            print(
                f"{suggested_threshold:.4f}"
            )

        else:
            print()
            print(
                "UYARI: Cevaplı ve cevapsız "
                "soruların skorları çakışıyor."
            )

            print(
                "Tek bir threshold kullanmak "
                "yeterli olmayabilir."
            )

    print("=" * 80)


if __name__ == "__main__":
    main()