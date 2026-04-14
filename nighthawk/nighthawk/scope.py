"""Guarda de escopo (hard-guard).

Objetivo: nenhum comando executado pelo agente pode atingir um host,
domínio, IP, CIDR, URL ou aplicação que não esteja dentro da lista de
`in_scope` do arquivo de autorização assinado. Se o guarda não conseguir
extrair o alvo do comando com confiança, ele bloqueia por padrão
(fail-closed).
"""
from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.parse import urlparse

import yaml


# --------------------------------------------------------------------------- #
# Modelos                                                                     #
# --------------------------------------------------------------------------- #


@dataclass
class Authorization:
    organization: str
    contact: str
    tester_name: str
    engagement_id: str
    starts_at: datetime
    ends_at: datetime
    in_scope: list[str]
    out_of_scope: list[str] = field(default_factory=list)
    signed: bool = False
    signature_note: str = ""

    def active(self, now: datetime | None = None) -> bool:
        now = now or datetime.now(timezone.utc)
        return self.starts_at <= now <= self.ends_at

    @classmethod
    def load(cls, path: Path) -> "Authorization":
        data = yaml.safe_load(path.read_text()) or {}
        def _dt(key):
            v = data.get(key)
            if isinstance(v, datetime):
                return v if v.tzinfo else v.replace(tzinfo=timezone.utc)
            if isinstance(v, str):
                return datetime.fromisoformat(v.replace("Z", "+00:00"))
            raise ValueError(f"authorization.{key} inválido")
        return cls(
            organization=str(data.get("organization", "")).strip(),
            contact=str(data.get("contact", "")).strip(),
            tester_name=str(data.get("tester_name", "")).strip(),
            engagement_id=str(data.get("engagement_id", "")).strip(),
            starts_at=_dt("starts_at"),
            ends_at=_dt("ends_at"),
            in_scope=list(data.get("in_scope") or []),
            out_of_scope=list(data.get("out_of_scope") or []),
            signed=bool(data.get("signed", False)),
            signature_note=str(data.get("signature_note", "")),
        )


# --------------------------------------------------------------------------- #
# Guarda de escopo                                                            #
# --------------------------------------------------------------------------- #


_HOST_TOKEN_RE = re.compile(
    r"""
    (?://)?                              # opcional esquema
    (?:[a-zA-Z0-9._-]+@)?                # opcional userinfo
    (?P<host>
        (?:\[[0-9a-fA-F:]+\])            # IPv6
      | (?:\d{1,3}(?:\.\d{1,3}){3})      # IPv4
      | (?:[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)+)  # domínio com ponto
    )
    (?::(?P<port>\d{1,5}))?              # porta opcional
    """,
    re.VERBOSE,
)

_URL_RE = re.compile(r"https?://[^\s'\"]+", re.IGNORECASE)

_CIDR_RE = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}/\d{1,2}\b")

# Tokens de flag que normalmente carregam um alvo
_TARGET_FLAGS = {
    "-u", "--url", "-d", "--domain", "-t", "--target", "-H", "--host",
    "-iU", "-iL", "-l", "--list",
}


class ScopeError(Exception):
    pass


@dataclass
class ScopeGuard:
    in_scope: list[str]
    out_of_scope: list[str] = field(default_factory=list)

    # ---- expansão ---- #

    def _iter_host_rules(self, rules: Iterable[str]):
        for raw in rules:
            r = raw.strip().lower()
            if not r:
                continue
            if "/" in r and _CIDR_RE.fullmatch(r):
                try:
                    yield ("cidr", ipaddress.ip_network(r, strict=False))
                    continue
                except ValueError:
                    pass
            if r.startswith("*."):
                yield ("wildcard", r[2:])
            elif r.startswith("http://") or r.startswith("https://"):
                p = urlparse(r)
                if p.hostname:
                    yield ("host", p.hostname)
            else:
                yield ("host", r)

    # ---- testes ---- #

    def host_in_scope(self, host: str) -> bool:
        host = host.strip().lower().rstrip(".")
        if not host:
            return False
        # out_of_scope tem prioridade
        for kind, v in self._iter_host_rules(self.out_of_scope):
            if self._host_matches(host, kind, v):
                return False
        for kind, v in self._iter_host_rules(self.in_scope):
            if self._host_matches(host, kind, v):
                return True
        return False

    @staticmethod
    def _host_matches(host: str, kind: str, v) -> bool:
        if kind == "host":
            return host == v
        if kind == "wildcard":
            return host == v or host.endswith("." + v)
        if kind == "cidr":
            try:
                return ipaddress.ip_address(host) in v
            except ValueError:
                return False
        return False

    # ---- extração de alvos de um comando ---- #

    def extract_targets(self, cmd: str) -> list[str]:
        """Heurística conservadora: tenta encontrar qualquer host/URL/IP."""
        targets: set[str] = set()

        for url in _URL_RE.findall(cmd):
            host = urlparse(url).hostname
            if host:
                targets.add(host.lower())

        for m in _HOST_TOKEN_RE.finditer(cmd):
            host = m.group("host")
            if not host:
                continue
            host = host.strip("[]").lower()
            # descarta coisas que não são realmente alvos
            if host in {"localhost", "127.0.0.1", "0.0.0.0"}:
                targets.add(host)
                continue
            if "." in host or ":" in host:
                targets.add(host)

        for cidr in _CIDR_RE.findall(cmd):
            targets.add(cidr.lower())

        return sorted(targets)

    def check_command(self, cmd: str) -> None:
        """Levanta ScopeError se algum alvo extraído estiver fora do escopo.

        Fail-closed: se não encontrarmos alvos e o comando parece tocar a
        rede (contém http://, https://, ou um tool de rede conhecido),
        rejeitamos também.
        """
        targets = self.extract_targets(cmd)
        network_touching = any(
            t in cmd for t in (
                "http://", "https://", "nmap", "masscan", "nuclei", "httpx",
                "ffuf", "gobuster", "dirsearch", "whatweb", "sqlmap", "wpscan",
                "dalfox", "amass", "subfinder", "naabu", "curl", "wget",
                "nikto", "feroxbuster", "katana", "waybackurls", "gau",
                "hydra", "medusa", "ssh", "telnet", "ftp", "dig", "host",
            )
        )
        if not targets:
            if network_touching:
                raise ScopeError(
                    "alvo não identificado pelo guarda de escopo em comando de rede"
                )
            return
        for tgt in targets:
            # CIDR alvo exige match exato de CIDR dentro do escopo
            if "/" in tgt and _CIDR_RE.fullmatch(tgt):
                net = ipaddress.ip_network(tgt, strict=False)
                ok = False
                for kind, v in self._iter_host_rules(self.in_scope):
                    if kind == "cidr" and net.subnet_of(v):
                        ok = True
                        break
                if not ok:
                    raise ScopeError(f"CIDR {tgt} fora do escopo")
                continue
            if tgt in {"localhost", "127.0.0.1", "0.0.0.0"}:
                continue
            if not self.host_in_scope(tgt):
                raise ScopeError(f"alvo {tgt} fora do escopo")


def guard_from_auth(auth: Authorization) -> ScopeGuard:
    return ScopeGuard(in_scope=auth.in_scope, out_of_scope=auth.out_of_scope)
