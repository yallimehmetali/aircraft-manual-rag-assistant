
from src.database import get_all_document_chunks


def main() -> None:


    records = get_all_document_chunks()

    if not records:
        print("Veritabanında kayıt bulunamadı.")
        return

    print(
        f"Toplam kayıt sayısı: {len(records)}"
    )

    for record in records:
        (
            record_id,
            document_name,
            system_name,
            section_title,
            page_number,
            chunk_text,
            embedding,
        ) = record

        embedding_status = (
            "Mevcut"
            if embedding
            else "Bulunmuyor"
        )

        print("\n" + "=" * 60)
        print(f"Kayıt ID: {record_id}")
        print(f"Doküman: {document_name}")
        print(f"Sistem: {system_name}")
        print(f"Bölüm: {section_title}")
        print(f"Sayfa: {page_number}")
        print(f"Embedding: {embedding_status}")
        print(f"Metin: {chunk_text}")


if __name__ == "__main__":
    main()