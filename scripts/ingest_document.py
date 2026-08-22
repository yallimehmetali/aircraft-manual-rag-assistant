

import json
from pathlib import Path

from src.chunker import create_chunks
from src.database import (
    create_database,
    delete_chunks_by_document,
    insert_multiple_chunks,
)
from src.document_loader import load_document
from src.embedding_service import EmbeddingService


def convert_embeddings_to_json(
    embeddings: list[list[float]],
) -> list[str]:


    return [
        json.dumps(embedding)
        for embedding in embeddings
    ]


def ingest_document(
    document_path: Path,
    system_name: str,
    embedding_service: EmbeddingService,
) -> None:


    print(f"Doküman okunuyor: {document_path}")

    document_text = load_document(document_path)

    chunks = create_chunks(
        text=document_text,
        max_words=120,
        overlap_words=20,
    )

    if not chunks:
        print("Dokümandan geçerli bir chunk oluşturulamadı.")
        return

    print(f"Oluşturulan chunk sayısı: {len(chunks)}")
    print("Embedding'ler oluşturuluyor...")

    embeddings = embedding_service.generate_embeddings(
        chunks
    )

    print(
        f"Oluşturulan embedding sayısı: "
        f"{len(embeddings)}"
    )

    json_embeddings = convert_embeddings_to_json(
        embeddings
    )

    deleted_count = delete_chunks_by_document(
        document_path.name
    )

    if deleted_count > 0:
        print(
            f"Eski kayıtlar silindi: {deleted_count}"
        )

    inserted_count = insert_multiple_chunks(
        document_name=document_path.name,
        system_name=system_name,
        chunks=chunks,
        embeddings=json_embeddings,
        section_title=None,
        page_number=None,
    )

    print(
        f"Veritabanına eklenen chunk sayısı: "
        f"{inserted_count}"
    )


def main() -> None:


    create_database()

    embedding_service = EmbeddingService()

    try:
        document_path = Path(
            "documents/hydraulic/sample_hydraulic.txt"
        )

        ingest_document(
            document_path=document_path,
            system_name="Hydraulic System",
            embedding_service=embedding_service,
        )

    finally:
        embedding_service.close()


if __name__ == "__main__":
    main()