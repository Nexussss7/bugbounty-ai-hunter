"""Parser para saída JSON do projectdiscovery/httpx."""
from __future__ import annotations

import json
from dataclasses import dataclass, field


@dataclass
class HttpxHost:
    url: str
    status_code: int = 0
    title: str = ""
    server: str = ""
    content_length: int = 0
    tech: list[str] = field(default_factory=list)
    ip: str = ""
    cname: list[str] = field(default_factory=list)
    cdn: bool = False


def parse_httpx(output: str) -> list[HttpxHost]:
    hosts: list[HttpxHost] = []
    for line in (output or "").splitlines():
        line = line.strip()
        if not line:
            continue
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        hosts.append(
            HttpxHost(
                url=obj.get("url", ""),
                status_code=int(obj.get("status_code") or obj.get("status-code") or 0),
                title=obj.get("title", "") or "",
                server=obj.get("webserver", "") or obj.get("server", ""),
                content_length=int(obj.get("content_length") or 0),
                tech=list(obj.get("tech") or obj.get("technologies") or []),
                ip=obj.get("host", "") or obj.get("a", [""])[0] if obj.get("a") else "",
                cname=list(obj.get("cname") or []),
                cdn=bool(obj.get("cdn", False)),
            )
        )
    return hosts
