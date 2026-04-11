"""Parser para saída JSONL do nuclei."""
from __future__ import annotations

import json
from dataclasses import dataclass


@dataclass
class NucleiFinding:
    template_id: str
    name: str
    severity: str
    url: str
    matcher_name: str = ""
    description: str = ""
    tags: tuple[str, ...] = ()
    cve: tuple[str, ...] = ()


def parse_nuclei(output: str) -> list[NucleiFinding]:
    findings: list[NucleiFinding] = []
    for line in (output or "").splitlines():
        line = line.strip()
        if not line or not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        info = obj.get("info") or {}
        classif = info.get("classification") or {}
        findings.append(
            NucleiFinding(
                template_id=obj.get("template-id") or obj.get("templateID") or "",
                name=info.get("name", ""),
                severity=(info.get("severity") or "unknown").lower(),
                url=obj.get("matched-at") or obj.get("host") or "",
                matcher_name=obj.get("matcher-name", ""),
                description=info.get("description", ""),
                tags=tuple(info.get("tags") or ()),
                cve=tuple(classif.get("cve-id") or ()),
            )
        )
    return findings
