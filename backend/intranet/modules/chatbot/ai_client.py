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
        last_err = None
        working = list(messages)
        for attempt in range(2):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=working,
                    tools=tools,
                    tool_choice="auto",
                    temperature=0.1 if attempt == 0 else 0.0,
                    max_tokens=700,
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
            except Exception as err:
                last_err = err
                if "tool_use_failed" in str(err) and attempt == 0:
                    names = ", ".join(t["function"]["name"] for t in tools)
                    working = [
                        *working,
                        {
                            "role": "system",
                            "content": f"Use ONLY exact function names: {names}.",
                        },
                    ]
                    continue
                raise
        raise last_err  # pragma: no cover

    def stream(self, messages: list[dict]) -> Iterator[str]:
        response = self.client.chat.completions.create(
            model=self.model, messages=messages, stream=True, max_tokens=700
        )
        for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:  # bỏ qua chunk rỗng
                yield chunk.choices[0].delta.content
