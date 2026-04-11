"""Seleciona o primeiro backend disponível (cost=0 first)."""
from __future__ import annotations

from ..config import LLMConfig
from .base import LLMBackend
from .ollama import OllamaBackend
from .openai_compat import OpenAICompatBackend, from_env


async def build_llm(cfg: LLMConfig) -> LLMBackend | None:
    for b in cfg.backends:
        if b.type == "ollama":
            backend = OllamaBackend(
                base_url=b.base_url or "http://127.0.0.1:11434",
                model=b.model or "llama3.1:8b",
            )
            if await backend.is_available():
                return backend
        elif b.type == "openai_compat":
            backend = from_env(b.model_default or "llama-3.1-70b-versatile")
            if await backend.is_available():
                return backend
    return None
