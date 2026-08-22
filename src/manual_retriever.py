

import json
import math
import re

from dataclasses import dataclass
from typing import Any

from src.embedding_service import (
    EmbeddingService,
)

from src.manual_database import (
    get_searchable_manual_chunks,
)


# Arama sırasında tek başına çok anlam taşımayan
# İngilizce kelimeler.
STOP_WORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "how",
    "in",
    "into",
    "is",
    "it",
    "of",
    "on",
    "or",
    "that",
    "the",
    "this",
    "to",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
}


# Asıl teknik içeriği taşımayan sayfalarda
# sık görülen ifadeler.
NOISE_PHRASES = {
    "TABLE OF CONTENTS",
    "LIST OF EFFECTIVE PAGES",
    "EFFECTIVE PAGES",
    "REVISION RECORD",
    "REVISION HIGHLIGHTS",
    "THIS PAGE INTENTIONALLY LEFT BLANK",
    "PAGE INTENTIONALLY LEFT BLANK",
    "INTENTIONALLY LEFT BLANK",
    "11-CONTENTS",
    "PAGE DATE COC",
}


@dataclass(frozen=True)
class ManualRetrievalResult:

    chunk_id: int
    manual_id: int

    file_name: str
    relative_path: str
    manual_type: str

    aircraft_model: str | None
    revision: str | None

    chunk_index: int
    page_start: int | None
    page_end: int | None

    ata_chapter: str | None
    ata_code: str | None

    system_name: str
    section_type: str
    section_title: str | None

    chunk_text: str
    word_count: int

    semantic_score: float
    keyword_score: float
    noise_penalty: float
    final_score: float

    @property
    def similarity_score(self) -> float:

        return self.final_score


def get_record_value(
    record: Any,
    key: str,
    default: Any = None,
) -> Any:

    try:
        value = record[key]

    except (
        KeyError,
        IndexError,
        TypeError,
    ):
        return default

    if value is None:
        return default

    return value


def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float],
) -> float:

    if not vector_a or not vector_b:
        return 0.0

    if len(vector_a) != len(vector_b):
        return 0.0

    dot_product = sum(
        value_a * value_b
        for value_a, value_b
        in zip(vector_a, vector_b)
    )

    norm_a = math.sqrt(
        sum(
            value * value
            for value in vector_a
        )
    )

    norm_b = math.sqrt(
        sum(
            value * value
            for value in vector_b
        )
    )

    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0

    return (
        dot_product
        / (norm_a * norm_b)
    )


def tokenize_text(
    text: str,
    remove_stop_words: bool = True,
) -> list[str]:

    tokens = re.findall(
        r"[a-zA-Z0-9]+",
        text.lower(),
    )

    if not remove_stop_words:
        return tokens

    return [
        token
        for token in tokens
        if token not in STOP_WORDS
    ]


def calculate_keyword_score(
    query: str,
    document_text: str,
) -> float:

    query_tokens = tokenize_text(
        query
    )

    document_tokens = tokenize_text(
        document_text
    )

    if not query_tokens:
        return 0.0

    query_token_set = set(
        query_tokens
    )

    document_token_set = set(
        document_tokens
    )

    matched_tokens = (
        query_token_set
        & document_token_set
    )

    unigram_score = (
        len(matched_tokens)
        / len(query_token_set)
    )

    query_bigrams = {
        " ".join(
            query_tokens[
                index:index + 2
            ]
        )
        for index in range(
            len(query_tokens) - 1
        )
    }

    document_bigrams = {
        " ".join(
            document_tokens[
                index:index + 2
            ]
        )
        for index in range(
            len(document_tokens) - 1
        )
    }

    if query_bigrams:
        matching_bigrams = (
            query_bigrams
            & document_bigrams
        )

        bigram_score = (
            len(matching_bigrams)
            / len(query_bigrams)
        )

    else:
        bigram_score = 0.0

    combined_score = (
        0.75 * unigram_score
        + 0.25 * bigram_score
    )

    return min(
        max(combined_score, 0.0),
        1.0,
    )


def calculate_noise_penalty(
    document_text: str,
) -> float:

    normalized_text = " ".join(
        document_text.upper().split()
    )

    matched_noise_count = sum(
        1
        for phrase in NOISE_PHRASES
        if phrase in normalized_text
    )

    if matched_noise_count == 0:
        return 0.0

    penalty = 0.18

    if matched_noise_count >= 2:
        penalty = 0.30

    if matched_noise_count >= 3:
        penalty = 0.40

    if normalized_text.count("PAGE") >= 4:
        penalty = max(
            penalty,
            0.35,
        )

    return penalty


def build_searchable_text(
    record: Any,
) -> str:

    values = [
        get_record_value(
            record,
            "ata_chapter",
        ),
        get_record_value(
            record,
            "ata_code",
        ),
        get_record_value(
            record,
            "system_name",
        ),
        get_record_value(
            record,
            "section_type",
        ),
        get_record_value(
            record,
            "section_title",
        ),
        get_record_value(
            record,
            "chunk_text",
        ),
    ]

    searchable_parts = [
        str(value).strip()
        for value in values
        if (
            value is not None
            and str(value).strip()
        )
    ]

    return "\n".join(
        searchable_parts
    )
def detect_preferred_manual_types(
    query: str,
) -> set[str]:

    normalized_query = query.lower()

    preferred_types: set[str] = set()

    # WDM
    wdm_keywords = {
        "wire",
        "wiring",
        "connector",
        "pin",
        "terminal",
        "electrical connection",
        "wire number",
    }

    # SSM
    ssm_keywords = {
        "schematic",
        "system schematic",
        "diagram",
        "system diagram",
        "how are they connected",
        "component relationship",
    }

    # AMM
    amm_keywords = {
        "remove",
        "removal",
        "install",
        "installation",
        "inspection",
        "maintenance procedure",
        "test procedure",
        "adjustment",
    }

    # FIM / TSM
    troubleshooting_keywords = {
        "fault",
        "fault isolation",
        "troubleshoot",
        "troubleshooting",
        "failure",
        "malfunction",
    }

    # CMM
    cmm_keywords = {
        "overhaul",
        "shop repair",
        "component repair",
        "disassembly",
        "assembly",
        "bench test",
    }

    if any(
        keyword in normalized_query
        for keyword in wdm_keywords
    ):
        preferred_types.add("WDM")

    if any(
        keyword in normalized_query
        for keyword in ssm_keywords
    ):
        preferred_types.add("SSM")

    if any(
        keyword in normalized_query
        for keyword in amm_keywords
    ):
        preferred_types.add("AMM")

    if any(
        keyword in normalized_query
        for keyword in troubleshooting_keywords
    ):
        preferred_types.add("FIM")
        preferred_types.add("TSM")

    if any(
        keyword in normalized_query
        for keyword in cmm_keywords
    ):
        preferred_types.add("CMM")

    return preferred_types


def calculate_manual_type_bonus(
    query: str,
    manual_type: str,
) -> float:

    preferred_types = detect_preferred_manual_types(
        query
    )

    if not preferred_types:
        return 0.0

    normalized_manual_type = (
        manual_type
        .strip()
        .upper()
    )

    if normalized_manual_type in preferred_types:
        return 0.15

    return 0.0

def retrieve_relevant_manual_chunks(
    query: str,
    embedding_service: EmbeddingService,
    manual_type: str | None = None,
    ata_chapter: str | None = None,
    system_name: str | None = None,
    top_k: int = 5,
    minimum_score: float | None = None,
) -> list[ManualRetrievalResult]:

    cleaned_query = query.strip()

    if not cleaned_query:
        raise ValueError(
            "Arama sorgusu boş olamaz."
        )

    if top_k <= 0:
        raise ValueError(
            "top_k sıfırdan büyük olmalıdır."
        )

    # Kullanıcı sorusu normal embedding yerine
    # instruction içeren query embedding ile işlenir.
    query_embedding = (
        embedding_service
        .generate_query_embedding(
            cleaned_query
        )
    )

    # Veritabanındaki aranabilir chunk kayıtları alınır.
    database_records = (
        get_searchable_manual_chunks(
            manual_type=manual_type,
            ata_chapter=ata_chapter,
            system_name=system_name,
        )
    )

    results: list[
        ManualRetrievalResult
    ] = []

    for record in database_records:
        embedding_text = get_record_value(
            record,
            "embedding",
            "",
        )

        if not embedding_text:
            continue

        try:
            document_embedding = json.loads(
                embedding_text
            )

        except (
            json.JSONDecodeError,
            TypeError,
        ):
            continue

        if not isinstance(
            document_embedding,
            list,
        ):
            continue

        try:
            document_embedding = [
                float(value)
                for value
                in document_embedding
            ]

        except (
            TypeError,
            ValueError,
        ):
            continue

        # Birinci skor:
        # Embedding tabanlı semantik benzerlik.
        semantic_score = (
            cosine_similarity(
                query_embedding,
                document_embedding,
            )
        )

        # Chunk metni ve metadata bilgileri
        # kelime eşleşmesi için birleştirilir.
        searchable_text = (
            build_searchable_text(
                record
            )
        )

        # İkinci skor:
        # Soru kelimelerinin chunk içinde bulunması.
        keyword_score = (
            calculate_keyword_score(
                query=cleaned_query,
                document_text=(
                    searchable_text
                ),
            )
        )

        # İçindekiler ve revizyon sayfaları
        # aşağı sıralanır.
        noise_penalty = (
            calculate_noise_penalty(
                searchable_text
            )
        )

        effective_manual_type = (
            get_record_value(
                record,
                "effective_manual_type",
                None,
            )
        )

        if not effective_manual_type:
            effective_manual_type = (
                get_record_value(
                    record,
                    "manual_type",
                    "Unclassified",
                )
            )

        manual_type_bonus = (
            calculate_manual_type_bonus(
                query=cleaned_query,
                manual_type=str(
                    effective_manual_type
                ),
            )
        )

        final_score = (
                0.55 * semantic_score
                + 0.45 * keyword_score
                + manual_type_bonus
                - noise_penalty
        )

        final_score = min(
            max(final_score, -1.0),
            1.0,
        )

        if (
            minimum_score is not None
            and final_score
            < minimum_score
        ):
            continue

        effective_manual_type = (
            get_record_value(
                record,
                "effective_manual_type",
                None,
            )
        )

        if not effective_manual_type:
            effective_manual_type = (
                get_record_value(
                    record,
                    "manual_type",
                    "Unclassified",
                )
            )

        result = ManualRetrievalResult(
            chunk_id=int(
                get_record_value(
                    record,
                    "chunk_id",
                    0,
                )
            ),

            manual_id=int(
                get_record_value(
                    record,
                    "manual_id",
                    0,
                )
            ),

            file_name=str(
                get_record_value(
                    record,
                    "file_name",
                    "Unknown",
                )
            ),

            relative_path=str(
                get_record_value(
                    record,
                    "relative_path",
                    "Unknown",
                )
            ),

            manual_type=str(
                effective_manual_type
                or "Unclassified"
            ),

            aircraft_model=(
                get_record_value(
                    record,
                    "aircraft_model",
                    None,
                )
            ),

            revision=(
                get_record_value(
                    record,
                    "revision",
                    None,
                )
            ),

            chunk_index=int(
                get_record_value(
                    record,
                    "chunk_index",
                    0,
                )
            ),

            page_start=(
                get_record_value(
                    record,
                    "page_start",
                    None,
                )
            ),

            page_end=(
                get_record_value(
                    record,
                    "page_end",
                    None,
                )
            ),

            ata_chapter=(
                get_record_value(
                    record,
                    "ata_chapter",
                    None,
                )
            ),

            ata_code=(
                get_record_value(
                    record,
                    "ata_code",
                    None,
                )
            ),

            system_name=str(
                get_record_value(
                    record,
                    "system_name",
                    "Unclassified",
                )
            ),

            section_type=str(
                get_record_value(
                    record,
                    "section_type",
                    "Unclassified",
                )
            ),

            section_title=(
                get_record_value(
                    record,
                    "section_title",
                    None,
                )
            ),

            chunk_text=str(
                get_record_value(
                    record,
                    "chunk_text",
                    "",
                )
            ),

            word_count=int(
                get_record_value(
                    record,
                    "word_count",
                    0,
                )
            ),

            semantic_score=float(
                semantic_score
            ),

            keyword_score=float(
                keyword_score
            ),

            noise_penalty=float(
                noise_penalty
            ),

            final_score=float(
                final_score
            ),
        )

        results.append(
            result
        )

    # Sonuçlar artık semantic_score yerine
    # final_score değerine göre sıralanır.
    results.sort(
        key=lambda item: item.final_score,
        reverse=True,
    )

    return results[:top_k]