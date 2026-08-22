

import json
from dataclasses import dataclass

import numpy as np

from src.database import get_all_document_chunks
from src.embedding_service import EmbeddingService


@dataclass
class RetrievalResult:

    chunk_id: int
    document_name: str
    system_name: str
    section_title: str | None
    page_number: int | None
    chunk_text: str
    similarity_score: float


def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float],
) -> float:

    array_a = np.array(vector_a, dtype=float)
    array_b = np.array(vector_b, dtype=float)

    if array_a.shape != array_b.shape:
        raise ValueError(
            "Karşılaştırılan embedding vektörlerinin boyutları aynı olmalıdır."
        )

    magnitude_a = np.linalg.norm(array_a)
    magnitude_b = np.linalg.norm(array_b)

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    similarity = np.dot(array_a, array_b) / (
        magnitude_a * magnitude_b
    )

    return float(similarity)


def retrieve_relevant_chunks(
    query: str,
    embedding_service: EmbeddingService,
    selected_system: str = "Tüm Sistemler",
    top_k: int = 3,
) -> list[RetrievalResult]:

    cleaned_query = query.strip()

    if not cleaned_query:
        raise ValueError("Arama sorgusu boş olamaz.")

    if top_k <= 0:
        raise ValueError("top_k değeri sıfırdan büyük olmalıdır.")

    query_embedding = embedding_service.generate_embedding(
        cleaned_query
    )

    database_records = get_all_document_chunks()

    results: list[RetrievalResult] = []

    for record in database_records:
        (
            chunk_id,
            document_name,
            system_name,
            section_title,
            page_number,
            chunk_text,
            embedding_text,
        ) = record

        if selected_system != "Tüm Sistemler":
            if system_name != selected_system:
                continue

        if not embedding_text:
            continue

        document_embedding = json.loads(
            embedding_text
        )

        similarity_score = cosine_similarity(
            query_embedding,
            document_embedding,
        )

        result = RetrievalResult(
            chunk_id=chunk_id,
            document_name=document_name,
            system_name=system_name,
            section_title=section_title,
            page_number=page_number,
            chunk_text=chunk_text,
            similarity_score=similarity_score,
        )

        results.append(result)

    results.sort(
        key=lambda item: item.similarity_score,
        reverse=True,
    )

    return results[:top_k]