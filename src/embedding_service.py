

from foundry_local_sdk import (
    Configuration,
    FoundryLocalManager,
)


# Kullanacağımız yerel embedding modelinin adı.
EMBEDDING_MODEL_ALIAS = "qwen3-embedding-0.6b"


# Kullanıcı sorusunu embedding modeline gönderirken
# sorunun hangi amaçla kullanılacağını açıklar.
QUERY_TASK_INSTRUCTION = (
    "Given an aircraft maintenance manual question, "
    "retrieve the most relevant passage that directly "
    "answers the question."
)


class EmbeddingService:


    def __init__(self) -> None:


        print(
            "Foundry Local embedding servisi "
            "başlatılıyor..."
        )

        config = Configuration(
            app_name="aeroassist",
        )

        try:
            FoundryLocalManager.initialize(
                config
            )

        except Exception as error:
            # Foundry Local aynı Python işlemi içinde
            # daha önce başlatılmış olabilir.
            error_message = str(error).lower()

            if (
                "already been initialized"
                not in error_message
            ):
                raise

        self.manager = (
            FoundryLocalManager.instance
        )

        print(
            f"Embedding modeli seçiliyor: "
            f"{EMBEDDING_MODEL_ALIAS}"
        )

        self.model = (
            self.manager.catalog.get_model(
                EMBEDDING_MODEL_ALIAS
            )
        )

        print(
            "Embedding modeli indiriliyor veya "
            "önbellekten kontrol ediliyor..."
        )

        self.model.download(
            lambda progress: print(
                f"\rModel hazırlığı: "
                f"%{progress:.1f}",
                end="",
                flush=True,
            )
        )

        print()

        print(
            "Embedding modeli belleğe "
            "yükleniyor..."
        )

        self.model.load()

        self.client = (
            self.model.get_embedding_client()
        )

        print(
            "Embedding modeli kullanıma hazır."
        )

    def generate_embedding(
        self,
        text: str,
    ) -> list[float]:


        cleaned_text = text.strip()

        if not cleaned_text:
            raise ValueError(
                "Embedding üretilecek metin "
                "boş olamaz."
            )

        response = (
            self.client.generate_embedding(
                cleaned_text
            )
        )

        if not response.data:
            raise RuntimeError(
                "Embedding modeli boş sonuç "
                "döndürdü."
            )

        embedding = (
            response.data[0].embedding
        )

        return list(embedding)

    def generate_query_embedding(
        self,
        query: str,
    ) -> list[float]:


        cleaned_query = query.strip()

        if not cleaned_query:
            raise ValueError(
                "Embedding üretilecek arama "
                "sorgusu boş olamaz."
            )

        instructed_query = (
            f"Instruct: "
            f"{QUERY_TASK_INSTRUCTION}\n"
            f"Query: {cleaned_query}"
        )

        return self.generate_embedding(
            instructed_query
        )

    def generate_embeddings(
        self,
        texts: list[str],
    ) -> list[list[float]]:


        if not texts:
            raise ValueError(
                "Embedding üretilecek metin "
                "listesi boş olamaz."
            )

        cleaned_texts = [
            text.strip()
            for text in texts
        ]

        if any(
            not text
            for text in cleaned_texts
        ):
            raise ValueError(
                "Embedding listesinde boş "
                "metin bulunamaz."
            )

        response = (
            self.client.generate_embeddings(
                cleaned_texts
            )
        )

        if not response.data:
            raise RuntimeError(
                "Embedding modeli boş sonuç "
                "döndürdü."
            )

        embeddings = [
            list(item.embedding)
            for item in response.data
        ]

        if (
            len(embeddings)
            != len(cleaned_texts)
        ):
            raise RuntimeError(
                "Metin sayısı ile üretilen "
                "embedding sayısı eşleşmiyor."
            )

        return embeddings

    def close(self) -> None:


        self.model.unload()

        print(
            "Embedding modeli kapatıldı."
        )


def main() -> None:

    service = EmbeddingService()

    try:
        document_text = (
            "Chapter 11 contains information "
            "about aircraft placards and markings."
        )

        document_embedding = (
            service.generate_embedding(
                document_text
            )
        )

        query = (
            "What is the purpose "
            "of Chapter 11?"
        )

        query_embedding = (
            service.generate_query_embedding(
                query
            )
        )

        print()
        print(
            "Doküman embedding boyutu: "
            f"{len(document_embedding)}"
        )

        print(
            "Sorgu embedding boyutu: "
            f"{len(query_embedding)}"
        )

    finally:
        service.close()


if __name__ == "__main__":
    main()