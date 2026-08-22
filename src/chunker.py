
def create_chunks(
    text: str,
    max_words: int = 180,
    overlap_words: int = 30,
) -> list[str]:


    if max_words <= 0:
        raise ValueError(
            "max_words sıfırdan büyük olmalıdır."
        )

    if overlap_words < 0:
        raise ValueError(
            "overlap_words negatif olamaz."
        )

    if overlap_words >= max_words:
        raise ValueError(
            "overlap_words, max_words değerinden küçük olmalıdır."
        )

    cleaned_text = " ".join(
        text
        .replace("\x00", " ")
        .replace("\u00a0", " ")
        .split()
    )

    if not cleaned_text:
        return []

    words = cleaned_text.split()

    step_size = max_words - overlap_words
    chunks: list[str] = []

    for start_index in range(
        0,
        len(words),
        step_size,
    ):
        end_index = start_index + max_words

        chunk_words = words[
            start_index:end_index
        ]

        if not chunk_words:
            break

        chunks.append(
            " ".join(chunk_words)
        )

        if end_index >= len(words):
            break

    return chunks


if __name__ == "__main__":
    sample_text = """
    A hydraulic system uses pressurized fluid to transmit power.
    Hydraulic pressure loss may result from low fluid quantity,
    pump malfunction, leakage, blocked hydraulic lines, or a
    pressure regulating valve fault. The reservoir stores the
    fluid required by the system.
    """

    generated_chunks = create_chunks(
        text=sample_text,
        max_words=20,
        overlap_words=5,
    )

    for index, chunk in enumerate(
        generated_chunks,
        start=1,
    ):
        print(f"\n--- Chunk {index} ---")
        print(chunk)
        print(
            f"Kelime sayısı: {len(chunk.split())}"
        )