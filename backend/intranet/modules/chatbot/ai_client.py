from collections.abc import Iterator
from typing import Protocol

from openai import OpenAI


class AiClient(Protocol):
    def stream(self, messages: list[dict]) -> Iterator[str]: ...


class OpenAICompatibleClient:
    def __init__(self, base_url: str, api_key: str, model: str, timeout: float):
        self.model = model
        self.client = OpenAI(
            base_url=base_url, api_key=api_key, timeout=timeout, max_retries=0
        )

    def stream(self, messages: list[dict]) -> Iterator[str]:
        response = self.client.chat.completions.create(
            model=self.model, messages=messages, stream=True
        )
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:  # bỏ qua chunk rỗng
                yield chunk.choices[0].delta.content
