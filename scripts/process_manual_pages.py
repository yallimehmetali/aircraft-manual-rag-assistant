

from pathlib import Path

from pypdf import PdfReader

from src.manual_classifier import (
    classify_manual_content,
    detect_manual_type,
)
from src.manual_database import (
    create_manual_database,
    delete_manual_content,
    get_manual_by_id,
    get_manual_pages,
    register_manual,
    update_manual_status,
    update_manual_type,
    upsert_manual_page,
)


MANUALS_ROOT = Path("documents/manuals")


# Tüm manuel için daha sonra None yapacağız.
MAX_PAGES: None = None

# Bu değerden daha kısa metinler boş veya yetersiz kabul edilir.
MIN_TEXT_LENGTH = 40

IGNORED_PAGE_PHRASES = {
    "THIS PAGE INTENTIONALLY LEFT BLANK",
    "PAGE INTENTIONALLY LEFT BLANK",
    "INTENTIONALLY LEFT BLANK",
    "BLANK PAGE",
}


def is_non_content_page(text: str) -> bool:


    normalized_text = " ".join(
        text.upper().split()
    )

    if not normalized_text:
        return True

    return any(
        phrase in normalized_text
        for phrase in IGNORED_PAGE_PHRASES
    )


def find_first_pdf() -> Path | None:


    pdf_files = sorted(
        MANUALS_ROOT.rglob("*.pdf")
    )

    if not pdf_files:
        return None

    return pdf_files[0]


def clean_page_text(text: str) -> str:


    return (
        text
        .replace("\x00", " ")
        .replace("\u00a0", " ")
        .strip()
    )


def process_manual(
    manual_path: Path,
) -> None:


    create_manual_database()

    detected_manual_type = detect_manual_type(
        manual_path=manual_path,
    )

    manual_id = register_manual(
        file_path=manual_path,
        manual_type=detected_manual_type,
    )

    print("=" * 70)
    print(f"Manuel: {manual_path.name}")
    print(f"Manuel ID: {manual_id}")
    print(f"İlk manuel türü: {detected_manual_type}")
    print("=" * 70)

    try:
        update_manual_status(
            manual_id=manual_id,
            processing_status="reading",
        )

        reader = PdfReader(manual_path)
        print(f"MAX_PAGES değeri: {MAX_PAGES}")
        print(f"PDF toplam sayfası: {len(reader.pages)}")
        total_pdf_pages = len(reader.pages)

        update_manual_status(
            manual_id=manual_id,
            processing_status="reading",
            page_count=total_pdf_pages,
        )

        print(f"PDF toplam sayfa sayısı: {total_pdf_pages}")

        if MAX_PAGES is None:
            pages_to_process = total_pdf_pages
        else:
            pages_to_process = min(
                MAX_PAGES,
                total_pdf_pages,
            )

        print(
            f"Bu testte işlenecek sayfa sayısı: "
            f"{pages_to_process}"
        )

        # Eski sayfa ve chunk kayıtlarını temizler.
        delete_manual_content(manual_id)

        inherited_ata_chapter: str | None = None
        inherited_manual_type: str | None = (
            detected_manual_type
            if detected_manual_type != "Unclassified"
            else None
        )

        processed_pages = 0
        pages_with_text = 0

        for page_index in range(pages_to_process):
            page_number = page_index + 1
            pdf_page = reader.pages[page_index]

            extracted_text = (
                pdf_page.extract_text()
                or ""
            )

            page_text = clean_page_text(
                extracted_text
            )

            non_content_page = is_non_content_page(
                page_text
            )

            if non_content_page:
                print(
                    f"PDF sayfası {page_number}: "
                    "Boş veya anlamsız sayfa, atlanıyor."
                )

                page_text = ""

                # Boş sayfaya önceki sayfanın ATA bilgisi aktarılmaz.
                classification = classify_manual_content(
                    text="",
                    manual_path=manual_path,
                    inherited_ata_chapter=None,
                    inherited_manual_type=inherited_manual_type,
                )

            else:
                has_sufficient_text = (
                        len(page_text) >= MIN_TEXT_LENGTH
                )

                if has_sufficient_text:
                    pages_with_text += 1

                classification = classify_manual_content(
                    text=page_text,
                    manual_path=manual_path,
                    inherited_ata_chapter=inherited_ata_chapter,
                    inherited_manual_type=inherited_manual_type,
                )

            if classification.ata_chapter:
                inherited_ata_chapter = (
                    classification.ata_chapter
                )

            if (
                classification.manual_type
                != "Unclassified"
            ):
                inherited_manual_type = (
                    classification.manual_type
                )

            upsert_manual_page(
                manual_id=manual_id,
                page_number=page_number,
                raw_text=page_text,
                manual_type=classification.manual_type,
                ata_chapter=classification.ata_chapter,
                ata_code=classification.ata_code,
                system_name=classification.system_name,
                section_type=classification.section_type,
                section_title=classification.section_title,
                classification_confidence=(
                    classification.confidence
                ),
            )

            processed_pages += 1

            print("\n" + "-" * 70)
            print(f"PDF sayfası: {page_number}")
            print(f"Metin uzunluğu: {len(page_text)}")
            print(
                f"Manuel türü: "
                f"{classification.manual_type}"
            )
            print(
                f"ATA chapter: "
                f"{classification.ata_chapter}"
            )
            print(
                f"ATA kodu: "
                f"{classification.ata_code}"
            )
            print(
                f"Sistem: "
                f"{classification.system_name}"
            )
            print(
                f"Bölüm türü: "
                f"{classification.section_type}"
            )
            print(
                f"Bölüm başlığı: "
                f"{classification.section_title}"
            )
            print(
                f"Güven puanı: "
                f"{classification.confidence}"
            )

        text_page_ratio = (
            pages_with_text / processed_pages
            if processed_pages
            else 0.0
        )

        # Sayfaların çok azından metin çıkıyorsa PDF taranmış olabilir.
        if (
            processed_pages >= 3
            and text_page_ratio < 0.20
        ):
            update_manual_status(
                manual_id=manual_id,
                processing_status="ocr_required",
                page_count=total_pdf_pages,
                error_message=(
                    "PDF sayfalarının büyük bölümünden "
                    "yeterli metin çıkarılamadı."
                ),
            )

            print("\nOCR gerekebilir.")
        else:
            final_manual_type = (
                inherited_manual_type
                or detected_manual_type
            )

            if final_manual_type != "Unclassified":
                update_manual_type(
                    manual_id=manual_id,
                    manual_type=final_manual_type,
                )

            update_manual_status(
                manual_id=manual_id,
                processing_status="classified",
                page_count=total_pdf_pages,
            )

        saved_pages = get_manual_pages(
            manual_id
        )

        manual_record = get_manual_by_id(
            manual_id
        )

        print("\n" + "=" * 70)
        print("SAYFA İŞLEME ÖZETİ")
        print("=" * 70)
        print(f"İşlenen sayfa: {processed_pages}")
        print(f"Metin bulunan sayfa: {pages_with_text}")
        print(
            f"Metinli sayfa oranı: "
            f"%{text_page_ratio * 100:.1f}"
        )
        print(
            f"Veritabanına kaydedilen sayfa: "
            f"{len(saved_pages)}"
        )
        print(
            f"Manuel durumu: "
            f"{manual_record['processing_status']}"
        )

    except Exception as error:
        update_manual_status(
            manual_id=manual_id,
            processing_status="failed",
            error_message=str(error),
        )

        print("\nManuel işlenirken hata oluştu:")
        print(error)

        raise


def main() -> None:


    manual_path = find_first_pdf()

    if manual_path is None:
        print(
            "documents/manuals klasöründe "
            "PDF bulunamadı."
        )
        return

    process_manual(manual_path)


if __name__ == "__main__":
    main()