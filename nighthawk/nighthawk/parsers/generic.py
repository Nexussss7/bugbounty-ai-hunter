"""Extratores genéricos para URLs e hosts a partir de texto livre."""
from __future__ import annotations

import re
from urllib.parse import urlparse

_URL_RE = re.compile(r"https?://[^\s'\"<>`]+", re.IGNORECASE)
_HOST_RE = re.compile(r"\b[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+\b")


def parse_generic_urls(text: str) -> list[str]:
    seen: set[str] = set()
    for m in _URL_RE.findall(text or ""):
        url = m.rstrip(".,);]}")
        seen.add(url)
    return sorted(seen)


def parse_generic_hosts(text: str) -> list[str]:
    hosts: set[str] = set()
    for m in _URL_RE.findall(text or ""):
        h = urlparse(m).hostname
        if h:
            hosts.add(h.lower())
    for m in _HOST_RE.findall(text or ""):
        if "." in m and not m.endswith("."):
            hosts.add(m.lower())
    return sorted(hosts)
