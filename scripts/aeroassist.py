

from src.manual_rag_service import (
    AeroAssistAnswer,
    ask_aeroassist,
)


EXIT_COMMANDS = {
    "exit",
    "quit",
    "q",
}


def create_page_label(
    page_start: int | None,
    page_end: int | None,
) -> str:

    if page_start is None:
        return "Not specified"

    if (
        page_end is None
        or page_end == page_start
    ):
        return str(page_start)

    return f"{page_start}-{page_end}"


def print_header() -> None:

    print()
    print("=" * 80)
    print("AEROASSIST")
    print("Aircraft Maintenance Manual Assistant")
    print("=" * 80)

    print()
    print(
        "Ask a technical question about the "
        "available aircraft maintenance manuals."
    )

    print(
        "Type 'exit' to close the application."
    )


def print_answer(
    result: AeroAssistAnswer,
) -> None:

    print()
    print("=" * 80)
    print("AEROASSIST ANSWER")
    print("=" * 80)
    print()

    print(
        result.answer
    )

    if not result.has_reliable_source:
        print()
        print(
            "No reliable manual source was found, "
            "so the local language model was not used."
        )
        return

    print()
    print("-" * 80)
    print("SOURCES")
    print("-" * 80)

    for index, source in enumerate(
        result.sources,
        start=1,
    ):
        page_label = (
            create_page_label(
                source.page_start,
                source.page_end,
            )
        )

        print()
        print(
            f"[{index}] "
            f"{source.file_name}"
        )

        print(
            f"    Manual type : "
            f"{source.manual_type}"
        )

        print(
            f"    ATA         : "
            f"{source.ata_code}"
        )

        print(
            f"    System      : "
            f"{source.system_name}"
        )

        print(
            f"    PDF page    : "
            f"{page_label}"
        )

        print(
            f"    Score       : "
            f"{source.final_score:.4f}"
        )


def process_question(
    question: str,
) -> None:

    print()
    print(
        "Searching the manual collection..."
    )

    result = ask_aeroassist(
        question
    )

    print_answer(
        result
    )


def main() -> None:

    print_header()

    while True:
        print()
        print("=" * 80)

        question = input(
            "Question: "
        ).strip()

        if not question:
            print(
                "The question cannot be empty."
            )
            continue

        if (
            question.lower()
            in EXIT_COMMANDS
        ):
            print()
            print(
                "Closing AeroAssist."
            )
            break

        try:
            process_question(
                question
            )

        except KeyboardInterrupt:
            print()
            print()
            print(
                "The current operation was "
                "cancelled by the user."
            )

        except Exception as error:
            print()
            print("=" * 80)
            print("AEROASSIST ERROR")
            print("=" * 80)

            print(
                f"Error type: "
                f"{type(error).__name__}"
            )

            print(
                f"Error message: "
                f"{error}"
            )

            print()
            print(
                "The application will remain open. "
                "You can ask another question."
            )


if __name__ == "__main__":
    main()