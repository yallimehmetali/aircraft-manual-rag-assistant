

from pathlib import Path

from src.manual_classifier import detect_manual_type
from src.manual_database import (
    create_manual_database,
    get_manual_by_id,
    get_manual_counts,
    register_manual,
)


MANUALS_ROOT = Path("documents/manuals")


def find_first_pdf() -> Path | None:


    pdf_files = sorted(
        MANUALS_ROOT.rglob("*.pdf")
    )

    if not pdf_files:
        return None

    return pdf_files[0]


def main() -> None:


    create_manual_database()

    manual_path = find_first_pdf()

    if manual_path is None:
        print(
            "documents/manuals klasöründe "
            "PDF manuel bulunamadı."
        )
        print(
            "Bir PDF ekledikten sonra testi "
            "yeniden çalıştır."
        )
        return

    manual_type = detect_manual_type(
        manual_path=manual_path,
    )

    manual_id = register_manual(
        file_path=manual_path,
        manual_type=manual_type,
    )

    manual_record = get_manual_by_id(
        manual_id
    )

    counts = get_manual_counts()

    print("\nManuel başarıyla kaydedildi.")
    print(f"Manuel ID: {manual_id}")
    print(f"Dosya: {manual_record['file_name']}")
    print(f"Yol: {manual_record['relative_path']}")
    print(f"Tür: {manual_record['manual_type']}")
    print(f"Boyut: {manual_record['file_size']} byte")
    print(f"Hash: {manual_record['file_hash']}")
    print(
        f"Durum: "
        f"{manual_record['processing_status']}"
    )

    print("\nVeritabanı özeti:")
    print(f"Manuel sayısı: {counts['manuals']}")
    print(f"Sayfa sayısı: {counts['pages']}")
    print(f"Chunk sayısı: {counts['chunks']}")


if __name__ == "__main__":
    main()