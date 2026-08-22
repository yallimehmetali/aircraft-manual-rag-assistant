"""Manual klasörlerindeki tüm PDF dosyalarını keşfeder."""

from dataclasses import dataclass
from pathlib import Path


# Projenin ana dizini.
PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Manuellerin bulunduğu ana klasör.
MANUALS_ROOT = (
    PROJECT_ROOT
    / "documents"
    / "manuals"
)


@dataclass(frozen=True)
class DiscoveredManual:
    """Bulunan bir manuel PDF dosyasının temel bilgilerini tutar."""

    file_name: str
    full_path: Path
    relative_path: str
    manual_type: str
    file_size_mb: float


def determine_manual_type(
    pdf_path: Path,
) -> str:
    """
    PDF'nin bulunduğu klasöre göre
    manuel türünü belirler.
    """

    try:
        relative_path = pdf_path.relative_to(
            MANUALS_ROOT
        )

    except ValueError:
        return "OTHER"

    # Örnek:
    # amm/chapter11.pdf
    #
    # parts[0] -> amm
    path_parts = relative_path.parts

    if not path_parts:
        return "OTHER"

    folder_name = (
        path_parts[0]
        .strip()
        .lower()
    )

    manual_type_mapping = {
        "amm": "AMM",
        "fim": "FIM",
        "tsm": "TSM",
        "ssm": "SSM",
        "wdm": "WDM",
        "cmm": "CMM",
        "training": "TRAINING",
        "other": "OTHER",
    }

    return manual_type_mapping.get(
        folder_name,
        "OTHER",
    )


def discover_manual_pdfs() -> list[DiscoveredManual]:
    """
    documents/manuals klasörünün altındaki
    bütün PDF dosyalarını recursive olarak bulur.
    """

    if not MANUALS_ROOT.exists():
        raise FileNotFoundError(
            f"Manual klasörü bulunamadı: "
            f"{MANUALS_ROOT}"
        )

    discovered_manuals: list[
        DiscoveredManual
    ] = []

    # rglob sayesinde bütün alt klasörlere bakılır.
    pdf_files = sorted(
        MANUALS_ROOT.rglob("*.pdf")
    )

    # Windows'ta bazı dosyalarda .PDF kullanılabilir.
    # Bu nedenle ayrıca tüm dosyaları kontrol ediyoruz.
    all_files = [
        path
        for path in MANUALS_ROOT.rglob("*")
        if (
            path.is_file()
            and path.suffix.lower() == ".pdf"
        )
    ]

    # Aynı dosyanın iki kez eklenmesini önle.
    pdf_files = sorted(
        set(pdf_files)
        | set(all_files)
    )

    for pdf_path in pdf_files:
        relative_path = (
            pdf_path
            .relative_to(MANUALS_ROOT)
            .as_posix()
        )

        manual_type = determine_manual_type(
            pdf_path
        )

        file_size_bytes = (
            pdf_path.stat().st_size
        )

        file_size_mb = (
            file_size_bytes
            / (1024 * 1024)
        )

        manual = DiscoveredManual(
            file_name=pdf_path.name,
            full_path=pdf_path,
            relative_path=relative_path,
            manual_type=manual_type,
            file_size_mb=file_size_mb,
        )

        discovered_manuals.append(
            manual
        )

    return discovered_manuals


def print_manual_summary(
    manuals: list[DiscoveredManual],
) -> None:
    """Bulunan PDF'leri terminalde düzenli şekilde gösterir."""

    print()
    print("=" * 72)
    print("AEROASSIST MANUAL DISCOVERY")
    print("=" * 72)

    if not manuals:
        print(
            "documents/manuals altında "
            "PDF bulunamadı."
        )
        return

    type_counts: dict[str, int] = {}

    for index, manual in enumerate(
        manuals,
        start=1,
    ):
        type_counts[
            manual.manual_type
        ] = (
            type_counts.get(
                manual.manual_type,
                0,
            )
            + 1
        )

        print()
        print(
            f"[{index}] {manual.file_name}"
        )

        print(
            f"    Tür       : "
            f"{manual.manual_type}"
        )

        print(
            f"    Yol       : "
            f"{manual.relative_path}"
        )

        print(
            f"    Boyut     : "
            f"{manual.file_size_mb:.2f} MB"
        )

    print()
    print("-" * 72)

    print(
        f"Toplam PDF: {len(manuals)}"
    )

    print()
    print("Manuel türlerine göre:")

    for manual_type in sorted(
        type_counts
    ):
        print(
            f"  {manual_type}: "
            f"{type_counts[manual_type]}"
        )

    print("=" * 72)


def main() -> None:
    """Tüm manuel PDF'lerini keşfeder ve özetini gösterir."""

    manuals = discover_manual_pdfs()

    print_manual_summary(
        manuals
    )


if __name__ == "__main__":
    main()