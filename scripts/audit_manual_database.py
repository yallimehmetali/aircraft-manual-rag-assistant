

from pathlib import Path

from src.manual_database import (
    get_all_manuals,
    get_manual_pages,
    get_manual_chunks,
)


PROJECT_ROOT = Path(__file__).resolve().parent.parent

MANUALS_ROOT = (
    PROJECT_ROOT
    / "documents"
    / "manuals"
)


def get_value(
    record: dict,
    key: str,
    default=None,
):


    value = record.get(
        key,
        default,
    )

    if value is None:
        return default

    return value


def audit_manual(
    manual: dict,
) -> dict:


    manual_id = int(
        manual["id"]
    )

    relative_path = str(
        manual["relative_path"]
    )

    physical_path = (
        MANUALS_ROOT
        / Path(relative_path)
    )

    pages = get_manual_pages(
        manual_id
    )

    chunks = get_manual_chunks(
        manual_id
    )

    actual_page_count = len(
        pages
    )

    actual_chunk_count = len(
        chunks
    )

    stored_page_count = get_value(
        manual,
        "page_count",
        0,
    )

    processing_status = str(
        get_value(
            manual,
            "processing_status",
            "unknown",
        )
    )

    pages_with_text = sum(
        1
        for page in pages
        if str(
            page.get(
                "raw_text",
                "",
            )
        ).strip()
    )

    embedded_chunks = sum(
        1
        for chunk in chunks
        if chunk.get(
            "embedding"
        )
    )

    problems: list[str] = []

    if not physical_path.exists():
        problems.append(
            "PDF dosyası diskte bulunamadı"
        )

    if processing_status != "completed":
        problems.append(
            f"processing_status={processing_status}"
        )

    if actual_page_count == 0:
        problems.append(
            "Database'de sayfa yok"
        )

    if actual_chunk_count == 0:
        problems.append(
            "Database'de chunk yok"
        )

    if (
        actual_chunk_count > 0
        and embedded_chunks == 0
    ):
        problems.append(
            "Chunk var fakat embedding yok"
        )

    if (
        stored_page_count
        and actual_page_count
        and stored_page_count
        != actual_page_count
    ):
        problems.append(
            (
                "Kayıtlı page_count ile "
                "gerçek sayfa kaydı uyuşmuyor"
            )
        )

    healthy = (
        len(problems) == 0
    )

    return {
        "manual_id": manual_id,
        "file_name": manual["file_name"],
        "relative_path": relative_path,
        "manual_type": get_value(
            manual,
            "manual_type",
            "Unclassified",
        ),
        "processing_status": (
            processing_status
        ),
        "stored_page_count": (
            stored_page_count
        ),
        "actual_page_count": (
            actual_page_count
        ),
        "pages_with_text": (
            pages_with_text
        ),
        "chunk_count": (
            actual_chunk_count
        ),
        "embedded_chunks": (
            embedded_chunks
        ),
        "healthy": healthy,
        "problems": problems,
    }


def print_manual_result(
    index: int,
    total: int,
    result: dict,
) -> None:


    status_symbol = (
        "OK"
        if result["healthy"]
        else "KONTROL"
    )

    print()
    print("-" * 72)

    print(
        f"[{index}/{total}] "
        f"{result['file_name']}"
    )

    print(
        f"Durum          : "
        f"{status_symbol}"
    )

    print(
        f"Manual ID      : "
        f"{result['manual_id']}"
    )

    print(
        f"Tür            : "
        f"{result['manual_type']}"
    )

    print(
        f"Yol            : "
        f"{result['relative_path']}"
    )

    print(
        f"DB status      : "
        f"{result['processing_status']}"
    )

    print(
        f"PDF sayfa      : "
        f"{result['stored_page_count']}"
    )

    print(
        f"DB sayfa       : "
        f"{result['actual_page_count']}"
    )

    print(
        f"Metinli sayfa  : "
        f"{result['pages_with_text']}"
    )

    print(
        f"Chunk          : "
        f"{result['chunk_count']}"
    )

    print(
        f"Embedding      : "
        f"{result['embedded_chunks']}"
    )

    if result["problems"]:
        print()
        print("Problemler:")

        for problem in result[
            "problems"
        ]:
            print(
                f"  - {problem}"
            )


def main() -> None:

    manuals = get_all_manuals()

    print()
    print("=" * 72)
    print("AEROASSIST MANUAL DATABASE AUDIT")
    print("=" * 72)

    if not manuals:
        print(
            "Database'de manuel bulunamadı."
        )
        return

    results: list[dict] = []

    for index, manual in enumerate(
        manuals,
        start=1,
    ):
        result = audit_manual(
            manual
        )

        results.append(
            result
        )

        print_manual_result(
            index=index,
            total=len(manuals),
            result=result,
        )

    healthy_count = sum(
        1
        for result in results
        if result["healthy"]
    )

    problem_count = (
        len(results)
        - healthy_count
    )

    total_pages = sum(
        result["actual_page_count"]
        for result in results
    )

    total_chunks = sum(
        result["chunk_count"]
        for result in results
    )

    total_embeddings = sum(
        result["embedded_chunks"]
        for result in results
    )

    print()
    print()
    print("=" * 72)
    print("AEROASSIST DATABASE SUMMARY")
    print("=" * 72)

    print(
        f"Toplam manuel      : "
        f"{len(results)}"
    )

    print(
        f"Sağlıklı manuel    : "
        f"{healthy_count}"
    )

    print(
        f"Kontrol gereken    : "
        f"{problem_count}"
    )

    print(
        f"Toplam sayfa       : "
        f"{total_pages}"
    )

    print(
        f"Toplam chunk       : "
        f"{total_chunks}"
    )

    print(
        f"Embedding'li chunk : "
        f"{total_embeddings}"
    )

    print("=" * 72)


if __name__ == "__main__":
    main()