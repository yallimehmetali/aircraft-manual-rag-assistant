

from src.retriever import RetrievalResult
from src.manual_retriever import ManualRetrievalResult


SYSTEM_PROMPT = """
Sen AeroAssist adlı bir uçak sistemleri teknik bilgi asistanısın.

Görevin, kullanıcının sorusunu yalnızca sana sağlanan teknik
doküman bağlamını kullanarak cevaplamaktır.

Kurallar:
1. Yalnızca verilen bağlamdaki bilgileri kullan.
2. Bağlamda yeterli bilgi yoksa bunu açıkça belirt.
3. Bilgi uydurma veya dokümanda bulunmayan bakım talimatı verme.
4. Cevabı teknik, anlaşılır ve düzenli bir Türkçe ile yaz.
5. Kullanılan kaynakları cevabın sonunda belirt.
6. Gerçek bakım işlemleri için güncel ve onaylı üretici
   dokümanlarının kullanılması gerektiğini hatırlat.
""".strip()


MANUAL_SYSTEM_PROMPT = """
You are AeroAssist, an aircraft maintenance manual assistant.

Use ONLY the provided aircraft maintenance manual text
to answer the user's question.

STRICT RULES:
1. Write the final answer only in ENGLISH.
2. Preserve important aircraft technical terms exactly as written
   in the manual.
3. Use only information supported by the provided manual text.
4. Do not invent or assume technical information.
5. Explain the answer clearly and technically.
6. Include useful supporting information when available.
7. Do not repeat the same sentence, clause, or technical fact.
8. If you have already stated a fact once, do not state it again.
9. Ignore unrelated multilingual examples.
10. Do not output reasoning or analysis.
11. Return only the final answer.
""".strip()

def build_context(
    retrieval_results: list[RetrievalResult],
) -> str:

    if not retrieval_results:
        return "İlgili doküman bağlamı bulunamadı."

    context_parts: list[str] = []

    for index, result in enumerate(
        retrieval_results,
        start=1,
    ):
        section = (
            result.section_title
            or "Belirtilmemiş"
        )

        page = (
            str(result.page_number)
            if result.page_number is not None
            else "Belirtilmemiş"
        )

        context_part = (
            f"[Kaynak {index}]\n"
            f"Doküman: {result.document_name}\n"
            f"Sistem: {result.system_name}\n"
            f"Bölüm: {section}\n"
            f"Sayfa: {page}\n"
            f"İçerik:\n{result.chunk_text}"
        )

        context_parts.append(
            context_part
        )

    return "\n\n".join(
        context_parts
    )


def build_user_prompt(
    question: str,
    retrieval_results: list[RetrievalResult],
) -> str:

    cleaned_question = question.strip()

    if not cleaned_question:
        raise ValueError(
            "Prompt oluşturulacak soru boş olamaz."
        )

    context = build_context(
        retrieval_results
    )

    return (
        "/no_think\n\n"
        f"MANUAL TEXT:\n"
        f"{context}\n\n"
        f"QUESTION:\n"
        f"{cleaned_question}\n\n"
        "Answer the question in English using only the provided manual text. "
        "Give a clear technical explanation. "
        "Preserve important aircraft technical terms exactly as written "
        "in the manual. "
        "Include relevant supporting details when they directly help "
        "answer the question. "
        "Do not add unsupported information. "
        "Do not repeat information. "
        "Do not repeat the question, instructions, file name, or metadata. "
        "Do not include reasoning or analysis. "
        "Return only the final answer."
    )


def create_manual_page_label(
    page_start: int | None,
    page_end: int | None,
) -> str:


    if page_start is None:
        return "Belirtilmemiş"

    if (
        page_end is None
        or page_start == page_end
    ):
        return str(page_start)

    return f"{page_start}-{page_end}"


def build_manual_context(
    retrieval_results: list[
        ManualRetrievalResult
    ],
) -> str:

    if not retrieval_results:
        return (
            "İlgili uçak bakım manueli "
            "bağlamı bulunamadı."
        )

    context_parts: list[str] = []

    for index, result in enumerate(
        retrieval_results,
        start=1,
    ):
        page_label = (
            create_manual_page_label(
                result.page_start,
                result.page_end,
            )
        )

        section_title = (
            result.section_title
            or "Belirtilmemiş"
        )

        ata_code = (
            result.ata_code
            or "Belirtilmemiş"
        )

        context_part = (
            f"[Kaynak {index}]\n"
            f"Manuel: {result.file_name}\n"
            f"Manuel türü: {result.manual_type}\n"
            f"PDF sayfası: {page_label}\n"
            f"ATA chapter: {result.ata_chapter}\n"
            f"ATA kodu: {ata_code}\n"
            f"Sistem: {result.system_name}\n"
            f"Bölüm türü: {result.section_type}\n"
            f"Bölüm başlığı: {section_title}\n"
            f"İçerik:\n{result.chunk_text}"
        )

        context_parts.append(
            context_part
        )

    return "\n\n".join(
        context_parts
    )


def build_manual_user_prompt(
    question: str,
    retrieval_results: list[
        ManualRetrievalResult
    ],
) -> str:


    cleaned_question = question.strip()

    if not cleaned_question:
        raise ValueError(
            "Prompt oluşturulacak manuel "
            "sorusu boş olamaz."
        )

    context = build_manual_context(
        retrieval_results
    )

    return (
        "/no_think\n\n"
        f"MANUAL TEXT:\n"
        f"{context}\n\n"
        f"QUESTION:\n"
        f"{cleaned_question}\n\n"
        "Answer the question in English using only the provided manual text. "
        "Write a detailed technical answer of approximately 80 to 120 words. "
        "Use at least 4 complete sentences when the manual contains enough "
        "information to support them. "
        "First answer the main point of the question directly. "
        "Then explain the relevant details contained in the manual. "
        "Preserve important aircraft technical terms exactly as written. "
        "Do not add unsupported information. "
        "Do not repeat information. "
        "Return only the final answer in English."
    )