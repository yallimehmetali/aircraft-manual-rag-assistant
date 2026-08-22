

import json
from typing import Any

from src.chunker import create_chunks
from src.embedding_service import EmbeddingService
from src.manual_database import (
    create_manual_database,
    delete_manual_chunks,
    get_all_manuals,
    get_manual_pages,
    insert_manual_chunks,
    update_manual_status,
)


CHUNK_MAX_WORDS = 300
CHUNK_OVERLAP_WORDS = 60

# Embedding modeline aynı anda gönderilecek chunk sayısı.
EMBEDDING_BATCH_SIZE = 8

# None: Sayfa kaydı bulunan bütün manuelleri işler.
# Örneğin 1 yazılırsa yalnızca ID değeri 1 olan manuel işlenir.
TARGET_MANUAL_ID: int | None = None

MIN_SEARCHABLE_WORDS = 12

IGNORED_CHUNK_PHRASES = {
    "THIS PAGE INTENTIONALLY LEFT BLANK",
    "PAGE INTENTIONALLY LEFT BLANK",
    "INTENTIONALLY LEFT BLANK",
    "BLANK PAGE",
}


def is_searchable_text(text: str) -> bool:


    normalized_text = " ".join(
        text.upper().split()
    )

    if not normalized_text:
        return False

    if any(
        phrase in normalized_text
        for phrase in IGNORED_CHUNK_PHRASES
    ):
        return False

    return len(text.split()) >= MIN_SEARCHABLE_WORDS


def embed_and_save_batch(
    chunk_batch: list[dict[str, Any]],
    embedding_service: EmbeddingService,
) -> int:


    if not chunk_batch:
        return 0

    chunk_texts = [
        record["chunk_text"]
        for record in chunk_batch
    ]

    embeddings = embedding_service.generate_embeddings(
        chunk_texts
    )

    if len(embeddings) != len(chunk_batch):
        raise RuntimeError(
            "Chunk sayısı ile embedding sayısı eşleşmedi."
        )

    for record, embedding in zip(
        chunk_batch,
        embeddings,
    ):
        record["embedding"] = json.dumps(
            embedding
        )

    return insert_manual_chunks(
        chunk_batch
    )


def process_one_manual(
    manual: dict[str, Any],
    embedding_service: EmbeddingService,
) -> None:


    manual_id = int(manual["id"])

    pages = get_manual_pages(
        manual_id
    )

    if not pages:
        print(
            f"Sayfa kaydı bulunmadığı için atlandı: "
            f"{manual['file_name']}"
        )
        return

    print("\n" + "=" * 70)
    print(f"Manuel ID: {manual_id}")
    print(f"Dosya: {manual['file_name']}")
    print(f"Sayfa kaydı: {len(pages)}")
    print("=" * 70)

    update_manual_status(
        manual_id=manual_id,
        processing_status="embedding",
    )

    deleted_count = delete_manual_chunks(
        manual_id
    )

    if deleted_count:
        print(
            f"Eski chunk kayıtları silindi: "
            f"{deleted_count}"
        )

    chunk_batch: list[dict[str, Any]] = []

    global_chunk_index = 0
    total_inserted = 0

    try:
        for page in pages:
            raw_text = (
                page["raw_text"]
                or ""
            ).strip()

            if not is_searchable_text(raw_text):
                print(
                    f"Sayfa {page['page_number']}: "
                    "Aranabilir teknik içerik bulunmadığı için atlandı."
                )
                continue

            page_chunks = create_chunks(
                text=raw_text,
                max_words=CHUNK_MAX_WORDS,
                overlap_words=CHUNK_OVERLAP_WORDS,
            )

            print(
                f"Sayfa {page['page_number']}: "
                f"{len(page_chunks)} chunk"
            )

            for chunk_text in page_chunks:
                global_chunk_index += 1

                chunk_record = {
                    "manual_id": manual_id,
                    "page_id": page["id"],
                    "chunk_index": global_chunk_index,
                    "page_start": page["page_number"],
                    "page_end": page["page_number"],
                    "manual_type": (
                        page["manual_type"]
                        or manual["manual_type"]
                        or "Unclassified"
                    ),
                    "ata_chapter": page["ata_chapter"],
                    "ata_code": page["ata_code"],
                    "system_name": (
                        page["system_name"]
                        or "Unclassified"
                    ),
                    "section_type": (
                        page["section_type"]
                        or "Unclassified"
                    ),
                    "section_title": page["section_title"],
                    "chunk_text": chunk_text,
                    "word_count": len(
                        chunk_text.split()
                    ),
                    "embedding": None,
                }

                chunk_batch.append(
                    chunk_record
                )

                if (
                    len(chunk_batch)
                    >= EMBEDDING_BATCH_SIZE
                ):
                    inserted_count = embed_and_save_batch(
                        chunk_batch=chunk_batch,
                        embedding_service=embedding_service,
                    )

                    total_inserted += inserted_count

                    print(
                        f"Kaydedilen toplam chunk: "
                        f"{total_inserted}"
                    )

                    chunk_batch.clear()

        if chunk_batch:
            inserted_count = embed_and_save_batch(
                chunk_batch=chunk_batch,
                embedding_service=embedding_service,
            )

            total_inserted += inserted_count
            chunk_batch.clear()

        if total_inserted == 0:
            raise RuntimeError(
                "Manuel sayfalarından geçerli chunk oluşturulamadı."
            )

        update_manual_status(
            manual_id=manual_id,
            processing_status="completed",
        )

        print("\nManuel chunk işlemi tamamlandı.")
        print(
            f"Toplam kaydedilen chunk: "
            f"{total_inserted}"
        )

    except Exception as error:
        delete_manual_chunks(
            manual_id
        )

        update_manual_status(
            manual_id=manual_id,
            processing_status="failed",
            error_message=str(error),
        )

        print(
            f"Manuel chunk işlemi başarısız: "
            f"{error}"
        )

        raise


def main() -> None:


    create_manual_database()

    manuals = get_all_manuals()

    if TARGET_MANUAL_ID is not None:
        manuals = [
            manual
            for manual in manuals
            if manual["id"] == TARGET_MANUAL_ID
        ]

    if not manuals:
        print(
            "İşlenecek manuel kaydı bulunamadı."
        )
        return

    embedding_service = EmbeddingService()

    try:
        for manual in manuals:
            process_one_manual(
                manual=manual,
                embedding_service=embedding_service,
            )

    finally:
        embedding_service.close()


if __name__ == "__main__":
    main()