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

    def complete_with_tools(self, messages: list[dict], tools: list[dict]) -> dict:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
        )
        msg = response.choices[0].message
        tool_calls = []
        for tc in msg.tool_calls or []:
            tool_calls.append({
                "id": tc.id,
                "type": "function",
                "function": {
                    "name": tc.function.name,
                    "arguments": tc.function.arguments or "{}",
                },
            })
        return {
            "content": msg.content or "",
            "tool_calls": tool_calls,
        }

    def stream(self, messages: list[dict]) -> Iterator[str]:
        response = self.client.chat.completions.create(
            model=self.model, messages=messages, stream=True
        )
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:  # bỏ qua chunk rỗng
                yield chunk.choices[0].delta.content
