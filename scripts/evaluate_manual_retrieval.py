

from dataclasses import dataclass

from src.embedding_service import EmbeddingService
from src.manual_retriever import (
    ManualRetrievalResult,
    retrieve_relevant_manual_chunks,
)


# Her soru için kaç aday sonuç alınacak?
TOP_K = 5


@dataclass(frozen=True)
class EvaluationQuestion:


    question: str
    expected_ata_chapter: str

    # Dosya adını biliyorsak ayrıca kontrol edebiliriz.
    expected_file_name: str | None = None


# ------------------------------------------------------------
# TEST SORULARI
# ------------------------------------------------------------

TEST_QUESTIONS = [
    # --------------------------------------------------------
    # ATA 11
    # --------------------------------------------------------

    EvaluationQuestion(
        question=(
            "What is the purpose of Chapter 11, "
            "and into which two sections is it divided?"
        ),
        expected_ata_chapter="11",
        expected_file_name="11___090.PDF",
    ),

    EvaluationQuestion(
        question=(
            "What information does Chapter 11 provide "
            "about aircraft placards and markings?"
        ),
        expected_ata_chapter="11",
        expected_file_name="11___090.PDF",
    ),

    EvaluationQuestion(
        question=(
            "Where can I find information about the "
            "aircraft's exterior and interior placards?"
        ),
        expected_ata_chapter="11",
        expected_file_name="11___090.PDF",
    ),

    # --------------------------------------------------------
    # ATA 21
    # --------------------------------------------------------

    EvaluationQuestion(
        question=(
            "What is the purpose of the "
            "air conditioning system?"
        ),
        expected_ata_chapter="21",
        expected_file_name="21___090.PDF",
    ),

    EvaluationQuestion(
        question=(
            "Which aircraft system is responsible "
            "for air conditioning?"
        ),
        expected_ata_chapter="21",
        expected_file_name="21___090.PDF",
    ),

    EvaluationQuestion(
        question=(
            "Where should I look for information "
            "about aircraft air conditioning?"
        ),
        expected_ata_chapter="21",
        expected_file_name="21___090.PDF",
    ),

    # --------------------------------------------------------
    # ATA 28
    # --------------------------------------------------------

    EvaluationQuestion(
        question=(
            "What are the main functions of "
            "the aircraft fuel system?"
        ),
        expected_ata_chapter="28",
        expected_file_name="28___090.PDF",
    ),

    EvaluationQuestion(
        question=(
            "Which chapter contains information "
            "about the airplane fuel system?"
        ),
        expected_ata_chapter="28",
        expected_file_name="28___090.PDF",
    ),

    EvaluationQuestion(
        question=(
            "Where can I find technical information "
            "about aircraft fuel?"
        ),
        expected_ata_chapter="28",
        expected_file_name="28___090.PDF",
    ),

    # --------------------------------------------------------
    # ATA 49
    # --------------------------------------------------------

    EvaluationQuestion(
        question=(
            "What is the purpose of the "
            "Auxiliary Power Unit (APU)?"
        ),
        expected_ata_chapter="49",
        expected_file_name="49___090.PDF",
    ),

    EvaluationQuestion(
        question=(
            "Where can I find information about "
            "the aircraft APU?"
        ),
        expected_ata_chapter="49",
        expected_file_name="49___090.PDF",
    ),

    EvaluationQuestion(
        question=(
            "Which chapter covers the "
            "Auxiliary Power Unit?"
        ),
        expected_ata_chapter="49",
        expected_file_name="49___090.PDF",
    ),
]


def is_correct_result(
    result: ManualRetrievalResult,
    test: EvaluationQuestion,
) -> bool:


    ata_correct = (
        result.ata_chapter
        == test.expected_ata_chapter
    )

    if not ata_correct:
        return False

    if test.expected_file_name is None:
        return True

    return (
        result.file_name.lower()
        == test.expected_file_name.lower()
    )


def get_first_correct_rank(
    results: list[ManualRetrievalResult],
    test: EvaluationQuestion,
) -> int | None:


    for rank, result in enumerate(
        results,
        start=1,
    ):
        if is_correct_result(
            result,
            test,
        ):
            return rank

    return None


def create_page_label(
    result: ManualRetrievalResult,
) -> str:


    if result.page_start is None:
        return "?"

    if (
        result.page_end is None
        or result.page_end == result.page_start
    ):
        return str(
            result.page_start
        )

    return (
        f"{result.page_start}"
        f"-{result.page_end}"
    )


def print_top_results(
    results: list[ManualRetrievalResult],
    limit: int = 3,
) -> None:


    print()
    print("İlk sonuçlar:")

    for rank, result in enumerate(
        results[:limit],
        start=1,
    ):
        page = create_page_label(
            result
        )

        print(
            f"  {rank}. "
            f"{result.final_score:.4f} | "
            f"ATA {result.ata_chapter} | "
            f"{result.file_name} | "
            f"Page {page}"
        )


def main() -> None:


    print()
    print("=" * 80)
    print("AEROASSIST RETRIEVAL EVALUATION")
    print("=" * 80)

    print(
        f"Test sorusu sayısı: "
        f"{len(TEST_QUESTIONS)}"
    )

    embedding_service = (
        EmbeddingService()
    )

    top_1_correct = 0
    top_3_correct = 0
    top_5_correct = 0

    reciprocal_rank_sum = 0.0

    try:
        for index, test in enumerate(
            TEST_QUESTIONS,
            start=1,
        ):
            print()
            print("=" * 80)

            print(
                f"TEST {index}/"
                f"{len(TEST_QUESTIONS)}"
            )

            print(
                f"Soru: {test.question}"
            )

            print(
                f"Beklenen ATA: "
                f"{test.expected_ata_chapter}"
            )

            if test.expected_file_name:
                print(
                    f"Beklenen PDF: "
                    f"{test.expected_file_name}"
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
                print()
                print(
                    "SONUÇ: FAIL"
                )

                print(
                    "Hiç retrieval sonucu bulunamadı."
                )

                continue

            first_correct_rank = (
                get_first_correct_rank(
                    results=results,
                    test=test,
                )
            )

            top_1_pass = (
                first_correct_rank == 1
            )

            top_3_pass = (
                first_correct_rank is not None
                and first_correct_rank <= 3
            )

            top_5_pass = (
                first_correct_rank is not None
                and first_correct_rank <= 5
            )

            if top_1_pass:
                top_1_correct += 1

            if top_3_pass:
                top_3_correct += 1

            if top_5_pass:
                top_5_correct += 1

            if first_correct_rank is not None:
                reciprocal_rank_sum += (
                    1.0
                    / first_correct_rank
                )

            print_top_results(
                results
            )

            print()

            if first_correct_rank is None:
                print(
                    "Top-5: FAIL"
                )

                print(
                    "Beklenen manuel Top-5 "
                    "sonuçları içinde bulunamadı."
                )

            else:
                print(
                    f"İlk doğru sonuç sırası: "
                    f"{first_correct_rank}"
                )

                print(
                    "Top-1: "
                    f"{'PASS' if top_1_pass else 'FAIL'}"
                )

                print(
                    "Top-3: "
                    f"{'PASS' if top_3_pass else 'FAIL'}"
                )

                print(
                    "Top-5: "
                    f"{'PASS' if top_5_pass else 'FAIL'}"
                )

    finally:
        embedding_service.close()

    total = len(
        TEST_QUESTIONS
    )

    top_1_accuracy = (
        top_1_correct
        / total
        * 100
    )

    top_3_accuracy = (
        top_3_correct
        / total
        * 100
    )

    top_5_accuracy = (
        top_5_correct
        / total
        * 100
    )

    mean_reciprocal_rank = (
        reciprocal_rank_sum
        / total
    )

    print()
    print()
    print("=" * 80)
    print("AEROASSIST EVALUATION SUMMARY")
    print("=" * 80)

    print(
        f"Toplam soru       : {total}"
    )

    print(
        f"Top-1 doğru       : "
        f"{top_1_correct}/{total}"
    )

    print(
        f"Top-3 doğru       : "
        f"{top_3_correct}/{total}"
    )

    print(
        f"Top-5 doğru       : "
        f"{top_5_correct}/{total}"
    )

    print()

    print(
        f"Top-1 Accuracy    : "
        f"{top_1_accuracy:.1f}%"
    )

    print(
        f"Top-3 Accuracy    : "
        f"{top_3_accuracy:.1f}%"
    )

    print(
        f"Top-5 Accuracy    : "
        f"{top_5_accuracy:.1f}%"
    )

    print(
        f"MRR               : "
        f"{mean_reciprocal_rank:.3f}"
    )

    print("=" * 80)


if __name__ == "__main__":
    main()