

from pathlib import Path

from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".pdf", ".txt"}


def load_text_file(file_path: Path) -> str:


    return file_path.read_text(
        encoding="utf-8",
        errors="ignore",
    )


def load_pdf_file(file_path: Path) -> str:


    reader = PdfReader(file_path)

    pages: list[str] = []

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = page.extract_text() or ""

        pages.append(
            f"\n--- Sayfa {page_number} ---\n"
            f"{page_text}"
        )

    return "\n".join(pages)


def load_document(file_path: str | Path) -> str:


    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Dosya bulunamadı: {path}"
        )

    extension = path.suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(
            f"Desteklenmeyen dosya türü: {extension}"
        )

    if extension == ".txt":
        return load_text_file(path)

    return load_pdf_file(path)


if __name__ == "__main__":
    test_file = Path(
        "documents/hydraulic/sample_hydraulic.txt"
    )

    document_text = load_document(test_file)

    print("Doküman başarıyla okundu.")
    print("-" * 50)
    print(document_text)    