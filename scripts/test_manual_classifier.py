

from pathlib import Path

from src.manual_classifier import (
    classify_manual_content,
)


def main() -> None:


    test_samples = [
        (
            Path(
                "documents/manuals/amm/"
                "aircraft_maintenance_manual.pdf"
            ),
            """
            29-10-00 HYDRAULIC POWER

            DESCRIPTION AND OPERATION

            The hydraulic power system supplies
            pressurized hydraulic fluid to the
            aircraft systems.
            """,
        ),
        (
            Path(
                "documents/manuals/fim/"
                "fault_isolation_manual.pdf"
            ),
            """
            28-22-00 FUEL DISTRIBUTION

            FAULT ISOLATION

            Fuel imbalance indication is displayed.
            Perform the applicable fault isolation task.
            """,
        ),
        (
            Path(
                "documents/manuals/wdm/"
                "wiring_diagram_manual.pdf"
            ),
            """
            24-61-00 ELECTRICAL POWER

            WIRING DIAGRAM

            Generator control and indication circuit.
            """,
        ),
    ]

    for manual_path, sample_text in test_samples:
        result = classify_manual_content(
            text=sample_text,
            manual_path=manual_path,
        )

        print("\n" + "=" * 70)
        print(f"Dosya: {manual_path.name}")
        print(f"Manuel türü: {result.manual_type}")
        print(f"ATA chapter: {result.ata_chapter}")
        print(f"ATA kodu: {result.ata_code}")
        print(f"Sistem: {result.system_name}")
        print(f"Bölüm türü: {result.section_type}")
        print(f"Bölüm başlığı: {result.section_title}")
        print(f"Güven puanı: {result.confidence}")
        print(f"Eşleşen başlık: {result.matched_heading}")


if __name__ == "__main__":
    main()