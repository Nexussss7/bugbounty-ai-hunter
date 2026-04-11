"""Interface comum dos backends de LLM."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class LLMMessage:
    role: str  # "system" | "user" | "assistant"
    content: str


@dataclass
class LLMResponse:
    content: str
    model: str
    backend: str
    prompt_tokens: int = 0
    completion_tokens: int = 0


class LLMBackend(Protocol):
    name: str
    model: str

    async def is_available(self) -> bool: ...

    async def chat(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> LLMResponse: ...
