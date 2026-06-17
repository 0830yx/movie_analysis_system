"""DeepSeek OpenAI 兼容客户端。"""

from __future__ import annotations

from typing import Any

from ..config import (
    CHAT_MAX_OUTPUT_TOKENS,
    DEEPSEEK_API_KEY,
    DEEPSEEK_BASE_URL,
    DEEPSEEK_MODEL,
)


class DeepSeekNotConfigured(Exception):
    pass


class DeepSeekClient:
    def __init__(self) -> None:
        if not DEEPSEEK_API_KEY:
            raise DeepSeekNotConfigured("未配置 DEEPSEEK_API_KEY")
        from openai import OpenAI

        self._client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
        self.model = DEEPSEEK_MODEL

    @staticmethod
    def is_configured() -> bool:
        key = DEEPSEEK_API_KEY
        if not key or key.startswith("your_"):
            return False
        return True

    @staticmethod
    def public_config() -> dict:
        return {
            "enabled": DeepSeekClient.is_configured(),
            "model": DEEPSEEK_MODEL,
            "provider": "DeepSeek",
        }

    def chat_completion(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        temperature: float = 0.5,
    ) -> Any:
        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": CHAT_MAX_OUTPUT_TOKENS,
        }
        if tools:
            kwargs["tools"] = tools
            kwargs["parallel_tool_calls"] = False
        return self._client.chat.completions.create(**kwargs)

    def chat_completion_stream(
        self,
        messages: list[dict[str, Any]],
        temperature: float = 0.5,
    ) -> Any:
        return self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=temperature,
            max_tokens=CHAT_MAX_OUTPUT_TOKENS,
            stream=True,
        )

    @staticmethod
    def message_to_dict(message: Any) -> dict[str, Any]:
        data: dict[str, Any] = {
            "role": message.role,
            "content": message.content or "",
        }
        if getattr(message, "tool_calls", None):
            data["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": tc.type,
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments or "{}",
                    },
                }
                for tc in message.tool_calls
            ]
        return data

    @staticmethod
    def parse_tool_calls(message: Any) -> list[dict[str, str]]:
        calls = []
        for tc in getattr(message, "tool_calls", None) or []:
            calls.append(
                {
                    "id": tc.id,
                    "name": tc.function.name,
                    "arguments": tc.function.arguments or "{}",
                }
            )
        return calls
