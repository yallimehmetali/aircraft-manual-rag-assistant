

from pathlib import Path

from src.chunker import create_chunks
from src.document_loader import load_document


def main() -> None:

    document_path = Path(
        "documents/hydraulic/sample_hydraulic.txt"
    )

    document_text = load_document(document_path)

    chunks = create_chunks(
        text=document_text,
        max_words=35,
        overlap_words=8,
    )

    print(f"Okunan dosya: {document_path.name}")
    print(f"Oluşturulan chunk sayısı: {len(chunks)}")

    for index, chunk in enumerate(chunks, start=1):
        print(f"\n--- Chunk {index} ---")
        print(chunk)


if __name__ == "__main__":
    main()