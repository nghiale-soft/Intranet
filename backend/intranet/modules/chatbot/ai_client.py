from collections.abc import Iterator
import re
import time
from typing import Protocol

from openai import OpenAI

RETRY_AFTER_RE = re.compile(r"try again in ([\d.]+)s", re.IGNORECASE)


def _is_transient_error(err: Exception) -> bool:
    status = getattr(err, "status_code", None)
    if status in (429, 500, 502, 503, 504):
        return True
    name = type(err).__name__
    return name in ("InternalServerError", "APIConnectionError", "APITimeoutError", "RateLimitError")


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
        for attempt in range(4):
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=working,
                    tools=tools,
                    tool_choice="auto",
                    temperature=0.1 if attempt == 0 else 0.0,
                    max_tokens=1500,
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
                err_str = str(err)
                if "rate_limit_exceeded" in err_str and attempt < 3:
                    m = RETRY_AFTER_RE.search(err_str)
                    wait_s = min(25.0, float(m.group(1)) + 0.8) if m else 5.0
                    time.sleep(wait_s)
                    continue
                if "tool_use_failed" in err_str and attempt < 3:
                    names = ", ".join(t["function"]["name"] for t in tools)
                    working = [
                        *messages,
                        {
                            "role": "system",
                            "content": f"Use ONLY exact function names: {names}.",
                        },
                    ]
                    continue
                if _is_transient_error(err) and attempt < 3:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise
        raise last_err  # pragma: no cover

    def stream(self, messages: list[dict]) -> Iterator[str]:
        last_err = None
        for attempt in range(4):
            try:
                response = self.client.chat.completions.create(
                    model=self.model, messages=messages, stream=True, max_tokens=1500
                )
                for chunk in response:
                    if chunk.choices and chunk.choices[0].delta.content:  # bỏ qua chunk rỗng
                        yield chunk.choices[0].delta.content
                return
            except Exception as err:
                last_err = err
                err_str = str(err)
                if "rate_limit_exceeded" in err_str and attempt < 3:
                    m = RETRY_AFTER_RE.search(err_str)
                    wait_s = min(25.0, float(m.group(1)) + 0.8) if m else 5.0
                    time.sleep(wait_s)
                    continue
                if _is_transient_error(err) and attempt < 3:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                raise
        raise last_err  # pragma: no cover
