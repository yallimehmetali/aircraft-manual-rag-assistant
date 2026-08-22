

import json
from pathlib import Path

from src.chunker import create_chunks
from src.database import (
    create_database,
    delete_chunks_by_document,
    insert_multiple_chunks,
)
from src.document_loader import (
    SUPPORTED_EXTENSIONS,
    load_document,
)
from src.embedding_service import EmbeddingService


DOCUMENTS_ROOT = Path("documents")

SYSTEM_FOLDERS = {
    "hydraulic": "Hydraulic System",
    "fuel": "Fuel System",
    "flight_controls": "Flight Control System",
}


def convert_embeddings_to_json(
    embeddings: list[list[float]],
) -> list[str]:


    return [
        json.dumps(embedding)
        for embedding in embeddings
    ]


def find_supported_documents(
    folder_path: Path,
) -> list[Path]:


    documents: list[Path] = []

    for file_path in folder_path.rglob("*"):
        if not file_path.is_file():
            continue

        if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        documents.append(file_path)

    return sorted(documents)


def create_document_identifier(
    document_path: Path,
) -> str:


    return document_path.relative_to(
        DOCUMENTS_ROOT
    ).as_posix()


def ingest_single_document(
    document_path: Path,
    system_name: str,
    embedding_service: EmbeddingService,
) -> int:


    document_identifier = create_document_identifier(
        document_path
    )

    print("\n" + "=" * 70)
    print(f"Doküman: {document_identifier}")
    print(f"Sistem: {system_name}")

    document_text = load_document(document_path)

    chunks = create_chunks(
        text=document_text,
        max_words=120,
        overlap_words=20,
    )

    if not chunks:
        print("Geçerli chunk oluşturulamadı.")
        return 0

    print(f"Chunk sayısı: {len(chunks)}")
    print("Embedding oluşturuluyor...")

    embeddings = embedding_service.generate_embeddings(
        chunks
    )

    json_embeddings = convert_embeddings_to_json(
        embeddings
    )

    deleted_count = delete_chunks_by_document(
        document_identifier
    )

    if deleted_count > 0:
        print(
            f"Eski kayıt sayısı silindi: "
            f"{deleted_count}"
        )

    inserted_count = insert_multiple_chunks(
        document_name=document_identifier,
        system_name=system_name,
        chunks=chunks,
        embeddings=json_embeddings,
        section_title=None,
        page_number=None,
    )

    print(
        f"Yeni eklenen chunk sayısı: "
        f"{inserted_count}"
    )

    return inserted_count


def main() -> None:


    create_database()

    embedding_service = EmbeddingService()

    total_documents = 0
    total_chunks = 0
    failed_documents: list[str] = []

    try:
        for folder_name, system_name in SYSTEM_FOLDERS.items():
            folder_path = DOCUMENTS_ROOT / folder_name

            if not folder_path.exists():
                print(
                    f"Klasör bulunamadı, atlanıyor: "
                    f"{folder_path}"
                )
                continue

            documents = find_supported_documents(
                folder_path
            )

            print("\n" + "#" * 70)
            print(f"Sistem klasörü: {folder_path}")
            print(f"Bulunan doküman sayısı: {len(documents)}")
            print("#" * 70)

            for document_path in documents:
                try:
                    inserted_count = ingest_single_document(
                        document_path=document_path,
                        system_name=system_name,
                        embedding_service=embedding_service,
                    )

                    total_documents += 1
                    total_chunks += inserted_count

                except Exception as error:
                    document_name = str(document_path)
                    failed_documents.append(document_name)

                    print(
                        f"Doküman işlenirken hata oluştu: "
                        f"{document_name}"
                    )
                    print(f"Hata: {error}")

    finally:
        embedding_service.close()

    print("\n" + "=" * 70)
    print("TOPLU AKTARIM ÖZETİ")
    print("=" * 70)
    print(f"İşlenen doküman sayısı: {total_documents}")
    print(f"Eklenen toplam chunk sayısı: {total_chunks}")
    print(f"Hatalı doküman sayısı: {len(failed_documents)}")

    if failed_documents:
        print("\nİşlenemeyen dokümanlar:")

        for document_name in failed_documents:
            print(f"- {document_name}")


if __name__ == "__main__":
    main()