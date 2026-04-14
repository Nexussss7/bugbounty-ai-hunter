"""Backend Ollama (local, gratuito, sem chaves)."""
from __future__ import annotations

from dataclasses import dataclass

import httpx

from .base import LLMMessage, LLMResponse


@dataclass
class OllamaBackend:
    base_url: str = "http://127.0.0.1:11434"
    model: str = "llama3.1:8b"
    name: str = "ollama"

    async def is_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=3) as c:
                r = await c.get(f"{self.base_url}/api/tags")
                if r.status_code != 200:
                    return False
                tags = {m.get("name", "") for m in (r.json().get("models") or [])}
                if not tags:
                    return False
                # Aceita qualquer variante do modelo configurado
                base = self.model.split(":")[0]
                return any(t.startswith(base) for t in tags) or self.model in tags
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
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens,
            },
        }
        async with httpx.AsyncClient(timeout=600) as c:
            r = await c.post(f"{self.base_url}/api/chat", json=payload)
            r.raise_for_status()
            data = r.json()
        content = (data.get("message") or {}).get("content", "")
        return LLMResponse(
            content=content,
            model=self.model,
            backend=self.name,
            prompt_tokens=int(data.get("prompt_eval_count", 0)),
            completion_tokens=int(data.get("eval_count", 0)),
        )
