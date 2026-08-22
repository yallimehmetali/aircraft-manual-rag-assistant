

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Final


ATA_SYSTEMS: Final[dict[str, str]] = {
    "00": "General",
    "05": "Time Limits / Maintenance Checks",
    "06": "Dimensions and Areas",
    "07": "Lifting and Shoring",
    "08": "Leveling and Weighing",
    "09": "Towing and Taxiing",
    "10": "Parking, Mooring, Storage and Return to Service",
    "11": "Placards and Markings",
    "12": "Servicing",
    "20": "Standard Practices – Airframe",
    "21": "Air Conditioning",
    "22": "Auto Flight",
    "23": "Communications",
    "24": "Electrical Power",
    "25": "Equipment / Furnishings",
    "26": "Fire Protection",
    "27": "Flight Controls",
    "28": "Fuel",
    "29": "Hydraulic Power",
    "30": "Ice and Rain Protection",
    "31": "Indicating / Recording Systems",
    "32": "Landing Gear",
    "33": "Lights",
    "34": "Navigation",
    "35": "Oxygen",
    "36": "Pneumatic",
    "37": "Vacuum",
    "38": "Water / Waste",
    "39": "Electrical-Electronic Panels",
    "42": "Integrated Modular Avionics",
    "44": "Cabin Systems",
    "45": "Central Maintenance System",
    "46": "Information Systems",
    "47": "Inert Gas System",
    "49": "Airborne Auxiliary Power",
    "51": "Standard Practices and Structures",
    "52": "Doors",
    "53": "Fuselage",
    "54": "Nacelles / Pylons",
    "55": "Stabilizers",
    "56": "Windows",
    "57": "Wings",
    "70": "Standard Practices – Engine",
    "71": "Power Plant",
    "72": "Engine",
    "73": "Engine Fuel and Control",
    "74": "Ignition",
    "75": "Air",
    "76": "Engine Controls",
    "77": "Engine Indicating",
    "78": "Exhaust",
    "79": "Oil",
    "80": "Starting",
}


MANUAL_FOLDER_TYPES: Final[dict[str, str]] = {
    "amm": "AMM",
    "fim": "FIM",
    "tsm": "TSM",
    "wdm": "WDM",
    "cmm": "CMM",
    "srm": "SRM",
    "ipc": "IPC",
    "mpd": "MPD",
    "mel": "MEL",
    "cdl": "CDL",
    "swpm": "SWPM",
    "training": "Training Manual",
}


MANUAL_TYPE_PATTERNS: Final[list[tuple[str, tuple[str, ...]]]] = [
    (
        "AMM",
        (
            r"\bAMM\b",
            r"AIRCRAFT MAINTENANCE MANUAL",
        ),
    ),
    (
        "FIM",
        (
            r"\bFIM\b",
            r"FAULT ISOLATION MANUAL",
        ),
    ),
    (
        "TSM",
        (
            r"\bTSM\b",
            r"TROUBLESHOOTING MANUAL",
            r"TROUBLE SHOOTING MANUAL",
        ),
    ),
    (
        "WDM",
        (
            r"\bWDM\b",
            r"WIRING DIAGRAM MANUAL",
        ),
    ),
    (
        "CMM",
        (
            r"\bCMM\b",
            r"COMPONENT MAINTENANCE MANUAL",
        ),
    ),
    (
        "SRM",
        (
            r"\bSRM\b",
            r"STRUCTURAL REPAIR MANUAL",
        ),
    ),
    (
        "IPC",
        (
            r"\bIPC\b",
            r"ILLUSTRATED PARTS CATALOG",
            r"ILLUSTRATED PARTS CATALOGUE",
        ),
    ),
    (
        "MPD",
        (
            r"\bMPD\b",
            r"MAINTENANCE PLANNING DOCUMENT",
        ),
    ),
    (
        "MEL",
        (
            r"\bMEL\b",
            r"MINIMUM EQUIPMENT LIST",
        ),
    ),
    (
        "CDL",
        (
            r"\bCDL\b",
            r"CONFIGURATION DEVIATION LIST",
        ),
    ),
    (
        "SWPM",
        (
            r"\bSWPM\b",
            r"STANDARD WIRING PRACTICES MANUAL",
        ),
    ),
    (
        "Training Manual",
        (
            r"TRAINING MANUAL",
            r"SYSTEMS TRAINING",
            r"COURSE NOTES",
        ),
    ),
]


SECTION_TYPE_PATTERNS: Final[list[tuple[str, tuple[str, ...]]]] = [
    (
        "Description and Operation",
        (
            r"DESCRIPTION\s+AND\s+OPERATION",
            r"DESCRIPTION\s*&\s*OPERATION",
        ),
    ),
    (
        "Fault Isolation",
        (
            r"FAULT\s+ISOLATION",
            r"TROUBLESHOOTING",
            r"TROUBLE\s+SHOOTING",
        ),
    ),
    (
        "Removal",
        (
            r"\bREMOVAL\b",
            r"REMOVE\s+THE",
        ),
    ),
    (
        "Installation",
        (
            r"\bINSTALLATION\b",
            r"INSTALL\s+THE",
        ),
    ),
    (
        "Removal / Installation",
        (
            r"REMOVAL\s*/\s*INSTALLATION",
            r"REMOVAL\s+AND\s+INSTALLATION",
        ),
    ),
    (
        "Adjustment / Test",
        (
            r"ADJUSTMENT\s*/\s*TEST",
            r"ADJUSTMENT\s+AND\s+TEST",
            r"OPERATIONAL\s+TEST",
            r"FUNCTIONAL\s+TEST",
        ),
    ),
    (
        "Inspection / Check",
        (
            r"INSPECTION\s*/\s*CHECK",
            r"INSPECTION\s+AND\s+CHECK",
            r"DETAILED\s+INSPECTION",
            r"GENERAL\s+VISUAL\s+INSPECTION",
        ),
    ),
    (
        "Maintenance Practices",
        (
            r"MAINTENANCE\s+PRACTICES",
            r"MAINTENANCE\s+PROCEDURES",
        ),
    ),
    (
        "Servicing",
        (
            r"\bSERVICING\b",
            r"REPLENISHMENT",
        ),
    ),
    (
        "Cleaning",
        (
            r"\bCLEANING\b",
            r"CLEANING\s*/\s*PAINTING",
        ),
    ),
    (
        "Repair",
        (
            r"\bREPAIR\b",
            r"REPAIR\s+PROCEDURE",
        ),
    ),
    (
        "Wiring Diagram",
        (
            r"WIRING\s+DIAGRAM",
            r"ELECTRICAL\s+SCHEMATIC",
            r"SCHEMATIC\s+DIAGRAM",
        ),
    ),
    (
        "Parts Data",
        (
            r"ILLUSTRATED\s+PARTS",
            r"PARTS\s+LIST",
            r"DETAILED\s+PARTS\s+LIST",
        ),
    ),
]


ATA_FULL_CODE_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"(?<!\d)"
    r"(?P<chapter>\d{2})\s*[-–—]\s*"
    r"(?P<section>\d{2})\s*[-–—]\s*"
    r"(?P<subject>\d{2})"
    r"(?!\d)"
)


ATA_CHAPTER_PATTERN: Final[re.Pattern[str]] = re.compile(
    r"\b(?:ATA|CHAPTER)\s*[-:]?\s*"
    r"(?P<chapter>\d{2})\b",
    flags=re.IGNORECASE,
)


@dataclass(frozen=True)
class ClassificationResult:


    manual_type: str
    ata_chapter: str | None
    ata_code: str | None
    system_name: str
    section_type: str
    section_title: str | None
    confidence: float
    matched_heading: str | None


def normalize_text(text: str) -> str:


    normalized_lines: list[str] = []

    for line in text.replace("\u00a0", " ").splitlines():
        cleaned_line = " ".join(line.split())

        if cleaned_line:
            normalized_lines.append(cleaned_line)

    return "\n".join(normalized_lines)


def detect_manual_type(
    manual_path: str | Path | None,
    text: str = "",
) -> str:


    if manual_path is not None:
        path = Path(manual_path)

        path_parts = {
            part.lower()
            for part in path.parts
        }

        for folder_name, manual_type in MANUAL_FOLDER_TYPES.items():
            if folder_name in path_parts:
                return manual_type

        searchable_path = (
            f"{path.stem} {path.name}"
        ).upper()

        for manual_type, patterns in MANUAL_TYPE_PATTERNS:
            for pattern in patterns:
                if re.search(
                    pattern,
                    searchable_path,
                    flags=re.IGNORECASE,
                ):
                    return manual_type

    searchable_text = normalize_text(text)[:4000]

    for manual_type, patterns in MANUAL_TYPE_PATTERNS:
        for pattern in patterns:
            if re.search(
                pattern,
                searchable_text,
                flags=re.IGNORECASE,
            ):
                return manual_type

    return "Unclassified"


def detect_ata_information(
    text: str,
    inherited_ata_chapter: str | None = None,
) -> tuple[str | None, str | None, str | None]:


    normalized_text = normalize_text(text)
    first_part = normalized_text[:6000]

    full_match = ATA_FULL_CODE_PATTERN.search(
        first_part
    )

    if full_match:
        chapter = full_match.group("chapter")
        section = full_match.group("section")
        subject = full_match.group("subject")

        ata_code = (
            f"{chapter}-{section}-{subject}"
        )

        matched_heading = extract_line_containing_match(
            normalized_text,
            full_match.group(0),
        )

        return chapter, ata_code, matched_heading

    chapter_match = ATA_CHAPTER_PATTERN.search(
        first_part
    )

    if chapter_match:
        chapter = chapter_match.group("chapter")

        matched_heading = extract_line_containing_match(
            normalized_text,
            chapter_match.group(0),
        )

        return chapter, None, matched_heading

    if inherited_ata_chapter:
        return inherited_ata_chapter, None, None

    return None, None, None


def extract_line_containing_match(
    text: str,
    matched_value: str,
) -> str | None:


    normalized_match = (
        matched_value
        .replace("–", "-")
        .replace("—", "-")
        .upper()
    )

    for line in text.splitlines():
        normalized_line = (
            line
            .replace("–", "-")
            .replace("—", "-")
            .upper()
        )

        if normalized_match in normalized_line:
            return line[:250]

    return None


def detect_section_type(text: str) -> str:


    searchable_text = normalize_text(text)[:6000]

    for section_type, patterns in SECTION_TYPE_PATTERNS:
        for pattern in patterns:
            if re.search(
                pattern,
                searchable_text,
                flags=re.IGNORECASE,
            ):
                return section_type

    return "Unclassified"


def detect_section_title(
    text: str,
    matched_heading: str | None = None,
) -> str | None:

    if matched_heading:
        return matched_heading

    ignored_phrases = (
        "COPYRIGHT",
        "REVISION",
        "PAGE INTENTIONALLY LEFT BLANK",
        "EFFECTIVITY",
        "CONFIDENTIAL",
        "TABLE OF CONTENTS",
    )

    lines = normalize_text(text).splitlines()

    for line in lines[:25]:
        upper_line = line.upper()

        if any(
            phrase in upper_line
            for phrase in ignored_phrases
        ):
            continue

        if len(line) < 4 or len(line) > 180:
            continue

        letter_count = sum(
            character.isalpha()
            for character in line
        )

        if letter_count < 4:
            continue

        return line

    return None


def get_system_name(
    ata_chapter: str | None,
) -> str:

    if ata_chapter is None:
        return "Unclassified"

    return ATA_SYSTEMS.get(
        ata_chapter,
        f"ATA {ata_chapter}",
    )


def calculate_confidence(
    manual_type: str,
    ata_chapter: str | None,
    ata_code: str | None,
    section_type: str,
    section_title: str | None,
) -> float:

    score = 0.0

    if manual_type != "Unclassified":
        score += 0.20

    if ata_code is not None:
        score += 0.45
    elif ata_chapter is not None:
        score += 0.35

    if section_type != "Unclassified":
        score += 0.20

    if section_title:
        score += 0.10

    return round(
        min(score, 0.95),
        2,
    )


def classify_manual_content(
    text: str,
    manual_path: str | Path | None = None,
    inherited_ata_chapter: str | None = None,
    inherited_manual_type: str | None = None,
) -> ClassificationResult:

    cleaned_text = normalize_text(text)

    if not cleaned_text:
        return ClassificationResult(
            manual_type=(
                inherited_manual_type
                or "Unclassified"
            ),
            ata_chapter=inherited_ata_chapter,
            ata_code=None,
            system_name=get_system_name(
                inherited_ata_chapter
            ),
            section_type="Unclassified",
            section_title=None,
            confidence=0.0,
            matched_heading=None,
        )

    detected_manual_type = detect_manual_type(
        manual_path=manual_path,
        text=cleaned_text,
    )

    manual_type = (
        detected_manual_type
        if detected_manual_type != "Unclassified"
        else inherited_manual_type or "Unclassified"
    )

    (
        ata_chapter,
        ata_code,
        matched_heading,
    ) = detect_ata_information(
        text=cleaned_text,
        inherited_ata_chapter=inherited_ata_chapter,
    )

    section_type = detect_section_type(
        cleaned_text
    )

    section_title = detect_section_title(
        text=cleaned_text,
        matched_heading=matched_heading,
    )

    system_name = get_system_name(
        ata_chapter
    )

    confidence = calculate_confidence(
        manual_type=manual_type,
        ata_chapter=ata_chapter,
        ata_code=ata_code,
        section_type=section_type,
        section_title=section_title,
    )

    return ClassificationResult(
        manual_type=manual_type,
        ata_chapter=ata_chapter,
        ata_code=ata_code,
        system_name=system_name,
        section_type=section_type,
        section_title=section_title,
        confidence=confidence,
        matched_heading=matched_heading,
    )