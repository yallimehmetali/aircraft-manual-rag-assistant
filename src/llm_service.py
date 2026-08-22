

from foundry_local_sdk import (
    Configuration,
    FoundryLocalManager,
)



CHAT_MODEL_ALIAS = "qwen3-4b"


class LLMService:


    def __init__(self) -> None:


        print("Foundry Local chat servisi başlatılıyor...")

        config = Configuration(
            app_name="aeroassist",
        )

        try:
            FoundryLocalManager.initialize(config)
        except Exception as error:
            if "already been initialized" not in str(error):
                raise

        self.manager = FoundryLocalManager.instance

        print(
            f"Chat modeli seçiliyor: "
            f"{CHAT_MODEL_ALIAS}"
        )

        self.model = self.manager.catalog.get_model(
            CHAT_MODEL_ALIAS
        )

        print("Chat modeli indiriliyor veya önbellekten kontrol ediliyor...")

        self.model.download(
            lambda progress: print(
                f"\rModel hazırlığı: %{progress:.1f}",
                end="",
                flush=True,
            )
        )

        print()

        print("Chat modeli belleğe yükleniyor...")

        self.model.load()

        self.client = self.model.get_chat_client()

        self.client.settings.temperature = 0.2
        self.client.settings.max_tokens = 180

        print("Chat modeli kullanıma hazır.")

    def generate_answer(
            self,
            system_prompt: str,
            user_prompt: str,
    ) -> str:


        cleaned_system_prompt = system_prompt.strip()
        cleaned_user_prompt = user_prompt.strip()

        if not cleaned_system_prompt:
            raise ValueError(
                "System prompt boş olamaz."
            )

        if not cleaned_user_prompt:
            raise ValueError(
                "User prompt boş olamaz."
            )

        messages = [
            {
                "role": "system",
                "content": cleaned_system_prompt,
            },
            {
                "role": "user",
                "content": cleaned_user_prompt,
            },
        ]

        response_parts: list[str] = []

        for chunk in self.client.complete_streaming_chat(
                messages
        ):
            # Bazı streaming parçalarında choices listesi boş olabilir.
            if not chunk.choices:
                continue

            choice = chunk.choices[0]

            # Bazı parçalarda delta veya content bulunmayabilir.
            if choice.delta is None:
                continue

            content = choice.delta.content or ""

            if content:
                response_parts.append(content)

        answer = "".join(response_parts).strip()

        if not answer:
            raise RuntimeError(
                "Yerel model boş cevap döndürdü."
            )

        return answer

    def close(self) -> None:


        self.model.unload()

        print("Chat modeli kapatıldı.")


if __name__ == "__main__":
    service = LLMService()

    try:
        answer = service.generate_answer(
            system_prompt=(
                "Sen teknik konuları kısa ve anlaşılır "
                "şekilde açıklayan bir asistansın."
            ),
            user_prompt=(
                "Hydraulic system ne işe yarar?"
            ),
        )

        print("\nModel cevabı:")
        print(answer)

    finally:
        service.close()