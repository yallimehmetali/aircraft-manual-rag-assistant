

from pathlib import Path

from src.embedding_service import EmbeddingService

from src.manual_database import (
    calculate_file_hash,
    delete_manual_content,
    get_manual_by_relative_path,
    get_manual_by_id,
)

from scripts.discover_manuals import (
    DiscoveredManual,
    discover_manual_pdfs,
)

from scripts.process_manual_pages import (
    process_manual,
)

from scripts.process_manual_chunks import (
    process_one_manual,
)


def get_existing_manual(
    manual: DiscoveredManual,
) -> dict | None:


    return get_manual_by_relative_path(
        manual.relative_path
    )


def manual_needs_processing(
    manual: DiscoveredManual,
    existing_manual: dict | None,
) -> tuple[bool, str]:

    # Database'de hiç yoksa yeni manueldir.
    if existing_manual is None:
        return (
            True,
            "Yeni manuel",
        )

    current_hash = calculate_file_hash(
        manual.full_path
    )

    stored_hash = existing_manual.get(
        "file_hash"
    )

    processing_status = (
        existing_manual.get(
            "processing_status"
        )
    )

    # Dosya değişmişse yeniden işle.
    if stored_hash != current_hash:
        return (
            True,
            "Dosya değişmiş",
        )

    # Önceki işlem tamamlanmadıysa yeniden dene.
    if processing_status != "completed":
        return (
            True,
            (
                "Önceki işlem tamamlanmamış "
                f"({processing_status})"
            ),
        )

    return (
        False,
        "Zaten güncel ve tamamlanmış",
    )


def prepare_existing_manual_for_reprocessing(
    existing_manual: dict | None,
) -> None:


    if existing_manual is None:
        return

    manual_id = int(
        existing_manual["id"]
    )

    print(
        f"Eski içerik temizleniyor "
        f"(manual_id={manual_id})..."
    )

    delete_manual_content(
        manual_id
    )


def process_single_manual_pages(
    manual: DiscoveredManual,
) -> dict:


    print()
    print(
        "Sayfalar çıkarılıyor ve "
        "sınıflandırılıyor..."
    )

    process_manual(
        manual.full_path
    )

    database_manual = (
        get_manual_by_relative_path(
            manual.relative_path
        )
    )

    if database_manual is None:
        raise RuntimeError(
            "Sayfa işlemi sonrasında manuel "
            "database kaydı bulunamadı."
        )

    return database_manual


def process_single_manual_chunks(
    manual_record: dict,
    embedding_service: EmbeddingService,
) -> None:


    print()
    print(
        "Chunk'lar oluşturuluyor ve "
        "embedding üretiliyor..."
    )

    process_one_manual(
        manual=manual_record,
        embedding_service=embedding_service,
    )


def process_all_manuals() -> None:


    print()
    print("=" * 72)
    print("AEROASSIST - ALL MANUAL PROCESSOR")
    print("=" * 72)

    manuals = discover_manual_pdfs()

    if not manuals:
        print(
            "İşlenecek PDF bulunamadı."
        )
        return

    print(
        f"Bulunan toplam PDF: "
        f"{len(manuals)}"
    )

    processed_count = 0
    skipped_count = 0
    failed_count = 0

    # Embedding modelini her PDF için tekrar tekrar
    # yüklememek için yalnızca gerektiğinde açacağız.
    embedding_service: (
        EmbeddingService | None
    ) = None

    try:
        for index, manual in enumerate(
            manuals,
            start=1,
        ):
            print()
            print("=" * 72)

            print(
                f"[{index}/{len(manuals)}] "
                f"{manual.file_name}"
            )

            print(
                f"Tür: {manual.manual_type}"
            )

            print(
                f"Yol: {manual.relative_path}"
            )

            print(
                f"Boyut: "
                f"{manual.file_size_mb:.2f} MB"
            )

            existing_manual = (
                get_existing_manual(
                    manual
                )
            )

            (
                needs_processing,
                reason,
            ) = manual_needs_processing(
                manual=manual,
                existing_manual=(
                    existing_manual
                ),
            )

            print(
                f"Durum: {reason}"
            )

            if not needs_processing:
                print(
                    "İşlem atlandı."
                )

                skipped_count += 1

                continue

            try:
                # Daha önce kayıtlı ancak yeniden
                # işlenecek bir manuel varsa eski
                # sayfa/chunk verileri temizlenir.
                prepare_existing_manual_for_reprocessing(
                    existing_manual
                )

                manual_record = (
                    process_single_manual_pages(
                        manual
                    )
                )

                # İlk PDF gerçekten chunk üretmeye
                # ihtiyaç duyduğunda embedding modelini aç.
                if embedding_service is None:
                    print()
                    print(
                        "Embedding servisi "
                        "başlatılıyor..."
                    )

                    embedding_service = (
                        EmbeddingService()
                    )

                process_single_manual_chunks(
                    manual_record=manual_record,
                    embedding_service=(
                        embedding_service
                    ),
                )

                # Son database kaydını kontrol et.
                updated_manual = get_manual_by_id(
                    int(
                        manual_record["id"]
                    )
                )

                print()
                print(
                    "Manuel başarıyla işlendi."
                )

                if updated_manual:
                    print(
                        f"Manual ID: "
                        f"{updated_manual['id']}"
                    )

                    print(
                        f"Sayfa sayısı: "
                        f"{updated_manual.get('page_count')}"
                    )

                    print(
                        f"Durum: "
                        f"{updated_manual.get('processing_status')}"
                    )

                processed_count += 1

            except Exception as error:
                failed_count += 1

                print()
                print(
                    "MANUEL İŞLENİRKEN HATA OLUŞTU"
                )

                print(
                    f"Hata türü: "
                    f"{type(error).__name__}"
                )

                print(
                    f"Hata: {error}"
                )

                # Tek PDF hata verdi diye diğer
                # PDF'lerin işlenmesini durdurmuyoruz.
                continue

    finally:
        if embedding_service is not None:
            embedding_service.close()

    print()
    print()
    print("=" * 72)
    print("AEROASSIST PROCESSING SUMMARY")
    print("=" * 72)

    print(
        f"Toplam PDF   : {len(manuals)}"
    )

    print(
        f"İşlenen      : {processed_count}"
    )

    print(
        f"Atlanan      : {skipped_count}"
    )

    print(
        f"Başarısız    : {failed_count}"
    )

    print("=" * 72)


def main() -> None:


    process_all_manuals()


if __name__ == "__main__":
    main()