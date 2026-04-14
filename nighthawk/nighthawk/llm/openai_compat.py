"""Backend genérico compatível com a API do OpenAI (Groq, OpenRouter, etc).

Nenhuma chave é hard-coded. Se as variáveis de ambiente não existirem, o
backend simplesmente se declara indisponível e o factory passa para o
próximo candidato. Zero custo ao usuário.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import httpx

from .base import LLMMessage, LLMResponse


@dataclass
class OpenAICompatBackend:
    base_url: str
    api_key: str
    model: str
    name: str = "openai_compat"

    async def is_available(self) -> bool:
        if not self.base_url or not self.api_key:
            return False
        try:
            async with httpx.AsyncClient(timeout=5) as c:
                r = await c.get(
                    f"{self.base_url.rstrip('/')}/models",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                )
                return r.status_code in (200, 401)  # 401 = chave errada, mas host ok
        except Exception:
            return False

    async def chat(
        self,
        messages: list[LLMMessage],
        temperature: float = 0.2,
        max_tokens: int = 1024,
    ) -> LLMResponse:
        payload = {
            "model": self.model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        async with httpx.AsyncClient(timeout=600) as c:
            r = await c.post(
                f"{self.base_url.rstrip('/')}/chat/completions",
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )
            r.raise_for_status()
            data = r.json()
        choice = (data.get("choices") or [{}])[0]
        content = (choice.get("message") or {}).get("content", "")
        usage = data.get("usage") or {}
        return LLMResponse(
            content=content,
            model=self.model,
            backend=self.name,
            prompt_tokens=int(usage.get("prompt_tokens", 0)),
            completion_tokens=int(usage.get("completion_tokens", 0)),
        )


def from_env(default_model: str) -> OpenAICompatBackend:
    return OpenAICompatBackend(
        base_url=os.environ.get("OPENAI_API_BASE", ""),
        api_key=os.environ.get("OPENAI_API_KEY", ""),
        model=os.environ.get("NIGHTHAWK_MODEL", default_model),
    )
