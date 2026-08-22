"""AeroAssist manual RAG service."""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from src.embedding_service import EmbeddingService
from src.llm_service import LLMService

from src.manual_retriever import (
    ManualRetrievalResult,
    retrieve_relevant_manual_chunks,
)

from src.prompt_builder import (
    MANUAL_SYSTEM_PROMPT,
    build_manual_user_prompt,
)

from src.manual_rag_config import (
    RETRIEVAL_TOP_K,
    MINIMUM_RETRIEVAL_SCORE,
)


# ============================================================
# RESULT MODEL
# ============================================================


@dataclass(frozen=True)
class AeroAssistAnswer:
    """
    Final result returned by AeroAssist.
    """

    question: str

    answer: str

    sources: list[
        ManualRetrievalResult
    ]

    has_reliable_source: bool

    top_score: float | None


# ============================================================
# RETRIEVAL QUERY NORMALIZATION
# ============================================================


def normalize_retrieval_query(
    question: str,
) -> str:
    """
    Simplify natural-language questions before retrieval.

    Generic phrases such as:

        "Where can I find information about..."

    do not contain much technical meaning.

    The retrieval system therefore removes these phrases
    while preserving important aircraft technical terms.

    Example:

        Original:
        Where can I find information about fuel system components?

        Retrieval query:
        fuel system components

    Important:
    The original question is still sent to the LLM.
    This function only changes the retrieval query.
    """

    original_question = (
        question.strip()
    )

    cleaned_query = (
        original_question
    )

    if not cleaned_query:
        return ""

    # --------------------------------------------------------
    # GENERIC SEARCH EXPRESSIONS
    # --------------------------------------------------------

    generic_patterns = [
        r"\bwhere can i find information about\b",
        r"\bwhere can i find information on\b",
        r"\bwhere can i find\b",
        r"\bwhere do i find\b",
        r"\bwhere is information about\b",
        r"\bcan you find information about\b",
        r"\bcan you find information on\b",
        r"\bcan you tell me about\b",
        r"\bcould you tell me about\b",
        r"\bi need information about\b",
        r"\bi need information on\b",
        r"\bi want information about\b",
        r"\binformation about\b",
        r"\binformation on\b",
        r"\btell me about\b",
        r"\bshow me information about\b",
        r"\bshow me\b",
    ]

    for pattern in generic_patterns:

        cleaned_query = re.sub(
            pattern,
            " ",
            cleaned_query,
            flags=re.IGNORECASE,
        )

    # --------------------------------------------------------
    # REMOVE QUESTION PUNCTUATION
    # --------------------------------------------------------

    cleaned_query = re.sub(
        r"[?]+$",
        "",
        cleaned_query,
    )

    # --------------------------------------------------------
    # NORMALIZE WHITESPACE
    # --------------------------------------------------------

    cleaned_query = re.sub(
        r"\s+",
        " ",
        cleaned_query,
    )

    cleaned_query = (
        cleaned_query.strip()
    )

    # --------------------------------------------------------
    # SAFETY FALLBACK
    # --------------------------------------------------------
    #
    # If normalization removes too much,
    # use the original question instead.
    # --------------------------------------------------------

    if len(
        cleaned_query.split()
    ) < 2:

        return original_question

    return cleaned_query


# ============================================================
# TEXT SIMILARITY
# ============================================================


def is_similar_text(
    text_a: str,
    text_b: str,
    threshold: float = 0.88,
) -> bool:
    """
    Check whether two text segments are highly similar.

    Used to remove repeated content generated
    by smaller local language models.
    """

    normalized_a = re.sub(
        r"\s+",
        " ",
        text_a.lower().strip(),
    )

    normalized_b = re.sub(
        r"\s+",
        " ",
        text_b.lower().strip(),
    )

    if not normalized_a:
        return False

    if not normalized_b:
        return False

    similarity = SequenceMatcher(
        None,
        normalized_a,
        normalized_b,
    ).ratio()

    return similarity >= threshold


# ============================================================
# SENTENCE REPETITION CLEANING
# ============================================================


def remove_repeated_sentences(
    text: str,
) -> str:
    """
    Remove repeated or highly similar sentences
    from the model response.
    """

    sentences = re.split(
        r"(?<=[.!?])\s+",
        text,
    )

    unique_sentences: list[str] = []

    for sentence in sentences:

        cleaned_sentence = (
            sentence.strip()
        )

        if not cleaned_sentence:
            continue

        repetition_found = any(
            is_similar_text(
                cleaned_sentence,
                previous_sentence,
            )
            for previous_sentence
            in unique_sentences
        )

        if repetition_found:
            continue

        unique_sentences.append(
            cleaned_sentence
        )

    return " ".join(
        unique_sentences
    ).strip()


# ============================================================
# CLAUSE REPETITION CLEANING
# ============================================================


def remove_repeated_clauses(
    text: str,
) -> str:
    """
    Reduce repeated clauses inside long
    language-model responses.
    """

    parts = re.split(
        r"([,;])",
        text,
    )

    if len(parts) <= 1:
        return text.strip()

    cleaned_parts: list[str] = []

    remembered_clauses: list[str] = []

    for part in parts:

        cleaned_part = (
            part.strip()
        )

        if not cleaned_part:
            continue

        if cleaned_part in {
            ",",
            ";",
        }:
            continue

        word_count = len(
            cleaned_part.split()
        )

        repetition_found = False

        # Very short text fragments are not checked
        # because similarity detection becomes unreliable.
        if word_count >= 5:

            repetition_found = any(
                is_similar_text(
                    cleaned_part,
                    previous_clause,
                )
                for previous_clause
                in remembered_clauses
            )

        if repetition_found:
            continue

        remembered_clauses.append(
            cleaned_part
        )

        cleaned_parts.append(
            cleaned_part
        )

    if not cleaned_parts:
        return ""

    result = ". ".join(
        part.rstrip(
            ".,; "
        )
        for part in cleaned_parts
    )

    result = (
        result.strip()
    )

    if (
        result
        and result[-1] not in ".!?"
    ):
        result += "."

    return result


# ============================================================
# MODEL OUTPUT CLEANING
# ============================================================


def clean_model_answer(
    answer: str,
) -> str:
    """
    Clean the raw response returned by the local LLM.

    Removes:

    - <think> blocks
    - isolated think tags
    - excessive whitespace
    - repeated sentences
    - repeated clauses
    """

    cleaned_answer = (
        answer.strip()
    )

    if not cleaned_answer:
        return ""

    # --------------------------------------------------------
    # REMOVE COMPLETE THINK BLOCKS
    # --------------------------------------------------------

    cleaned_answer = re.sub(
        r"<think>.*?</think>",
        "",
        cleaned_answer,
        flags=(
            re.IGNORECASE
            | re.DOTALL
        ),
    )

    # --------------------------------------------------------
    # REMOVE ISOLATED THINK TAGS
    # --------------------------------------------------------

    cleaned_answer = re.sub(
        r"</?think>",
        "",
        cleaned_answer,
        flags=re.IGNORECASE,
    )

    # --------------------------------------------------------
    # WHITESPACE CLEANING
    # --------------------------------------------------------

    cleaned_answer = re.sub(
        r"[ \t]+",
        " ",
        cleaned_answer,
    )

    cleaned_answer = re.sub(
        r"\n{3,}",
        "\n\n",
        cleaned_answer,
    )

    cleaned_answer = (
        cleaned_answer.strip()
    )

    # --------------------------------------------------------
    # REMOVE REPEATED SENTENCES
    # --------------------------------------------------------

    cleaned_answer = (
        remove_repeated_sentences(
            cleaned_answer
        )
    )

    # --------------------------------------------------------
    # REMOVE REPEATED CLAUSES
    # --------------------------------------------------------

    cleaned_answer = (
        remove_repeated_clauses(
            cleaned_answer
        )
    )

    return cleaned_answer.strip()


# ============================================================
# MANUAL RETRIEVAL
# ============================================================


def retrieve_manual_sources(
    question: str,
) -> list[ManualRetrievalResult]:
    """
    Retrieve relevant aircraft manual chunks.

    The user's natural-language question is first normalized
    for retrieval.

    A single global retrieval threshold is used for
    every indexed manual type.
    """

    cleaned_question = (
        question.strip()
    )

    if not cleaned_question:

        raise ValueError(
            "Question cannot be empty."
        )

    # --------------------------------------------------------
    # BUILD RETRIEVAL QUERY
    # --------------------------------------------------------

    retrieval_query = (
        normalize_retrieval_query(
            cleaned_question
        )
    )

    # --------------------------------------------------------
    # EMBEDDING SERVICE
    # --------------------------------------------------------

    embedding_service = (
        EmbeddingService()
    )

    try:

        results = (
            retrieve_relevant_manual_chunks(
                query=retrieval_query,

                embedding_service=(
                    embedding_service
                ),

                manual_type=None,

                ata_chapter=None,

                system_name=None,

                top_k=RETRIEVAL_TOP_K,

                minimum_score=(
                    MINIMUM_RETRIEVAL_SCORE
                ),
            )
        )

    finally:

        embedding_service.close()

    return results


# ============================================================
# ANSWER GENERATION
# ============================================================


def generate_answer_from_sources(
    question: str,
    sources: list[
        ManualRetrievalResult
    ],
) -> str:
    """
    Generate an English technical answer using
    reliable retrieved manual sources.
    """

    cleaned_question = (
        question.strip()
    )

    if not cleaned_question:

        raise ValueError(
            "Question cannot be empty."
        )

    if not sources:

        raise ValueError(
            "No reliable manual sources "
            "were provided to the LLM."
        )

    # --------------------------------------------------------
    # BUILD RAG PROMPT
    # --------------------------------------------------------
    #
    # IMPORTANT:
    #
    # We send the ORIGINAL user question to the LLM,
    # not the normalized retrieval query.
    #
    # --------------------------------------------------------

    user_prompt = (
        build_manual_user_prompt(
            question=cleaned_question,
            retrieval_results=sources,
        )
    )

    # --------------------------------------------------------
    # LOCAL LLM
    # --------------------------------------------------------

    llm_service = (
        LLMService()
    )

    try:

        raw_answer = (
            llm_service.generate_answer(
                system_prompt=(
                    MANUAL_SYSTEM_PROMPT
                ),

                user_prompt=(
                    user_prompt
                ),
            )
        )

    finally:

        llm_service.close()

    # --------------------------------------------------------
    # CLEAN MODEL OUTPUT
    # --------------------------------------------------------

    cleaned_answer = (
        clean_model_answer(
            raw_answer
        )
    )

    return cleaned_answer


# ============================================================
# MAIN AEROASSIST RAG PIPELINE
# ============================================================


def ask_aeroassist(
    question: str,
) -> AeroAssistAnswer:
    """
    Main AeroAssist RAG function.

    Pipeline:

    1. Validate the user question
    2. Normalize the question for retrieval
    3. Generate the retrieval embedding
    4. Search indexed aircraft manual chunks
    5. Apply the global retrieval threshold
    6. Stop if no reliable source exists
    7. Send the original question and retrieved sources
       to the local language model
    8. Clean the model output
    9. Return the answer and manual references
    """

    cleaned_question = (
        question.strip()
    )

    if not cleaned_question:

        raise ValueError(
            "Question cannot be empty."
        )

    # --------------------------------------------------------
    # RETRIEVAL
    # --------------------------------------------------------

    sources = (
        retrieve_manual_sources(
            cleaned_question
        )
    )

    # --------------------------------------------------------
    # NO-ANSWER CONDITION
    # --------------------------------------------------------

    if not sources:

        return AeroAssistAnswer(
            question=cleaned_question,

            answer=(
                "The available manual collection "
                "does not contain enough reliable "
                "information to answer this question."
            ),

            sources=[],

            has_reliable_source=False,

            top_score=None,
        )

    # --------------------------------------------------------
    # TOP RETRIEVAL SCORE
    # --------------------------------------------------------

    top_score = (
        sources[0].final_score
    )

    # --------------------------------------------------------
    # GENERATE LLM ANSWER
    # --------------------------------------------------------

    answer = (
        generate_answer_from_sources(
            question=cleaned_question,
            sources=sources,
        )
    )

    # --------------------------------------------------------
    # EMPTY MODEL RESPONSE
    # --------------------------------------------------------

    if not answer:

        answer = (
            "Reliable manual content was found, "
            "but the local language model could "
            "not generate a valid answer."
        )

    # --------------------------------------------------------
    # FINAL RESULT
    # --------------------------------------------------------

    return AeroAssistAnswer(
        question=cleaned_question,

        answer=answer,

        sources=sources,

        has_reliable_source=True,

        top_score=top_score,
    )