

from dataclasses import dataclass

from src.manual_rag_service import (
    ask_aeroassist,
    retrieve_manual_sources,
)


@dataclass(frozen=True)
class RegressionCase:


    name: str
    question: str

    should_have_source: bool

    expected_manual_type: str | None = None
    expected_ata_chapter: str | None = None
    expected_file_name: str | None = None


# ============================================================
# RETRIEVAL / CONFIDENCE TESTLERİ
# ============================================================

TEST_CASES = [
    RegressionCase(
        name="AMM - ATA 11",
        question=(
            "What information does Chapter 11 provide "
            "about aircraft placards and markings?"
        ),
        should_have_source=True,
        expected_manual_type="AMM",
        expected_ata_chapter="11",
        expected_file_name="11___090.PDF",
    ),

    RegressionCase(
        name="AMM - ATA 21",
        question=(
            "What is the purpose of the "
            "air conditioning system?"
        ),
        should_have_source=True,
        expected_manual_type="AMM",
        expected_ata_chapter="21",
        expected_file_name="21___090.PDF",
    ),

    RegressionCase(
        name="AMM - ATA 28",
        question=(
            "What are the main functions of "
            "the aircraft fuel system?"
        ),
        should_have_source=True,
        expected_manual_type="AMM",
        expected_ata_chapter="28",
        expected_file_name="28___090.PDF",
    ),

    RegressionCase(
        name="AMM - ATA 49",
        question=(
            "What is the purpose of the "
            "Auxiliary Power Unit?"
        ),
        should_have_source=True,
        expected_manual_type="AMM",
        expected_ata_chapter="49",
        expected_file_name="49___090.PDF",
    ),

    RegressionCase(
        name="WDM - ATA 28",
        question=(
            "Where can I find the wiring, connector "
            "and pin connections for the fuel system components?"
        ),
        should_have_source=True,
        expected_manual_type="WDM",
        expected_ata_chapter="28",
        expected_file_name="28___020.PDF",
    ),

    RegressionCase(
        name="NO ANSWER - Landing Gear Tire",
        question=(
            "What is the correct tire pressure "
            "for the main landing gear?"
        ),
        should_have_source=False,
    ),

    RegressionCase(
        name="NO ANSWER - Elevator Removal",
        question=(
            "What is the procedure for removing "
            "the left elevator?"
        ),
        should_have_source=False,
    ),
]


def check_source_case(
    test: RegressionCase,
) -> tuple[bool, str]:


    sources = retrieve_manual_sources(
        test.question
    )

    # --------------------------------------------------------
    # CEVAP OLMAMASI GEREKEN TEST
    # --------------------------------------------------------

    if not test.should_have_source:
        if not sources:
            return (
                True,
                "Güvenilir kaynak bulunmadı.",
            )

        top = sources[0]

        return (
            False,
            (
                "Kaynak bulunmaması gerekiyordu fakat "
                f"{top.file_name} / "
                f"{top.manual_type} / "
                f"ATA {top.ata_code} "
                f"skor={top.final_score:.4f} bulundu."
            ),
        )

    # --------------------------------------------------------
    # CEVAP OLMASI GEREKEN TEST
    # --------------------------------------------------------

    if not sources:
        return (
            False,
            "Güvenilir kaynak bulunamadı.",
        )

    top = sources[0]

    problems: list[str] = []

    if (
        test.expected_manual_type is not None
        and top.manual_type.upper()
        != test.expected_manual_type.upper()
    ):
        problems.append(
            (
                "Manuel türü yanlış: "
                f"{top.manual_type}"
            )
        )

    if (
        test.expected_ata_chapter is not None
        and top.ata_chapter
        != test.expected_ata_chapter
    ):
        problems.append(
            (
                "ATA chapter yanlış: "
                f"{top.ata_chapter}"
            )
        )

    if (
        test.expected_file_name is not None
        and top.file_name.lower()
        != test.expected_file_name.lower()
    ):
        problems.append(
            (
                "PDF yanlış: "
                f"{top.file_name}"
            )
        )

    if problems:
        return (
            False,
            " | ".join(problems),
        )

    return (
        True,
        (
            f"{top.manual_type} | "
            f"{top.file_name} | "
            f"ATA {top.ata_code} | "
            f"Page {top.page_start} | "
            f"Score {top.final_score:.4f}"
        ),
    )


def run_retrieval_regression() -> bool:


    print()
    print("=" * 80)
    print("AEROASSIST v1.0 - RETRIEVAL REGRESSION")
    print("=" * 80)

    passed = 0
    failed = 0

    for index, test in enumerate(
        TEST_CASES,
        start=1,
    ):
        print()
        print(
            f"[{index}/{len(TEST_CASES)}] "
            f"{test.name}"
        )

        print(
            f"Soru: {test.question}"
        )

        try:
            success, message = (
                check_source_case(
                    test
                )
            )

        except Exception as error:
            success = False
            message = (
                f"{type(error).__name__}: "
                f"{error}"
            )

        if success:
            passed += 1
            print("SONUÇ: PASS")

        else:
            failed += 1
            print("SONUÇ: FAIL")

        print(
            f"Detay: {message}"
        )

    total = len(
        TEST_CASES
    )

    accuracy = (
        passed
        / total
        * 100
    )

    print()
    print("=" * 80)
    print("RETRIEVAL REGRESSION SUMMARY")
    print("=" * 80)

    print(
        f"Toplam : {total}"
    )

    print(
        f"PASS   : {passed}"
    )

    print(
        f"FAIL   : {failed}"
    )

    print(
        f"Başarı : {accuracy:.1f}%"
    )

    print("=" * 80)

    return failed == 0


def run_end_to_end_smoke_test() -> bool:


    print()
    print()
    print("=" * 80)
    print("AEROASSIST v1.0 - END-TO-END SMOKE TEST")
    print("=" * 80)

    smoke_questions = [
        (
            "AMM",
            "What are the main functions "
            "of the aircraft fuel system?",
            True,
        ),

        (
            "WDM",
            "Where can I find the wiring, connector "
            "and pin connections for the fuel system components?",
            True,
        ),

        (
            "NO ANSWER",
            "What is the correct tire pressure "
            "for the main landing gear?",
            False,
        ),
    ]

    passed = 0

    for index, (
        name,
        question,
        should_answer,
    ) in enumerate(
        smoke_questions,
        start=1,
    ):
        print()
        print("-" * 80)

        print(
            f"SMOKE {index}: {name}"
        )

        print(
            f"Soru: {question}"
        )

        try:
            result = ask_aeroassist(
                question
            )

        except Exception as error:
            print(
                "SONUÇ: FAIL"
            )

            print(
                f"Hata: "
                f"{type(error).__name__}: "
                f"{error}"
            )

            continue

        if should_answer:
            success = (
                result.has_reliable_source
                and bool(
                    result.answer.strip()
                )
                and bool(
                    result.sources
                )
            )

        else:
            success = (
                not result.has_reliable_source
                and not result.sources
            )

        if success:
            passed += 1
            print("SONUÇ: PASS")

        else:
            print("SONUÇ: FAIL")

        print(
            f"Reliable source: "
            f"{result.has_reliable_source}"
        )

        print(
            f"Top score: "
            f"{result.top_score}"
        )

        print()

        print("Cevap:")

        print(
            result.answer
        )

        if result.sources:
            top = result.sources[0]

            print()
            print(
                "Top kaynak: "
                f"{top.manual_type} | "
                f"{top.file_name} | "
                f"ATA {top.ata_code} | "
                f"Page {top.page_start}"
            )

    total = len(
        smoke_questions
    )

    print()
    print("=" * 80)
    print("END-TO-END SUMMARY")
    print("=" * 80)

    print(
        f"PASS: {passed}/{total}"
    )

    print("=" * 80)

    return passed == total


def main() -> None:


    print()
    print("=" * 80)
    print("AEROASSIST v1.0 FINAL REGRESSION TEST")
    print("=" * 80)

    retrieval_success = (
        run_retrieval_regression()
    )

    if not retrieval_success:
        print()
        print(
            "Retrieval regression testinde hata var."
        )

        print(
            "End-to-end test çalıştırılmadan "
            "önce retrieval problemlerini düzeltin."
        )

        return

    end_to_end_success = (
        run_end_to_end_smoke_test()
    )

    print()
    print()
    print("=" * 80)
    print("FINAL RESULT")
    print("=" * 80)

    if (
        retrieval_success
        and end_to_end_success
    ):
        print(
            "AEROASSIST v1.0 REGRESSION: PASS"
        )

        print()
        print(
            "Temel RAG motoru final testleri "
            "başarıyla geçti."
        )

    else:
        print(
            "AEROASSIST v1.0 REGRESSION: FAIL"
        )

        print()
        print(
            "En az bir temel sistem testi başarısız."
        )

    print("=" * 80)


if __name__ == "__main__":
    main()