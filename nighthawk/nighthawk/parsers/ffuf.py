"""Parser para saída JSON do ffuf (-o out.json -of json)."""
from __future__ import annotations

import json
from dataclasses import dataclass


@dataclass
class FfufResult:
    url: str
    status: int
    length: int
    words: int
    lines: int
    input_value: str = ""


def parse_ffuf(output: str) -> list[FfufResult]:
    out: list[FfufResult] = []
    text = (output or "").strip()
    if not text:
        return out
    try:
        obj = json.loads(text)
    except Exception:
        # tenta extrair o bloco JSON se houver preâmbulo
        idx = text.find("{")
        if idx == -1:
            return out
        try:
            obj = json.loads(text[idx:])
        except Exception:
            return out
    for r in obj.get("results") or []:
        out.append(
            FfufResult(
                url=r.get("url", ""),
                status=int(r.get("status") or 0),
                length=int(r.get("length") or 0),
                words=int(r.get("words") or 0),
                lines=int(r.get("lines") or 0),
                input_value=(r.get("input") or {}).get("FUZZ", "") if isinstance(r.get("input"), dict) else "",
            )
        )
    return out
