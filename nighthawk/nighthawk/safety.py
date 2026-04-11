"""Portão de ações destrutivas.

Compara cada comando contra:
  - hard blocklist (bloqueio absoluto)
  - soft blocklist (requer confirmação humana, salvo --yolo)
  - limite global de tentativas de senha
  - heurísticas de destruição (rm, dd, shutdown, etc.)
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .config import SafetyConfig


class SafetyError(Exception):
    pass


class NeedsHumanConfirmation(Exception):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass
class SafetyGate:
    cfg: SafetyConfig
    yolo: bool = False
    confirmer: callable = None  # type: ignore[assignment]

    def check(self, cmd: str) -> None:
        low = cmd.lower()

        # hard blocklist — imediato
        for tok in self.cfg.hard_blocklist:
            if tok.lower() in low:
                raise SafetyError(f"hard-blocked: {tok}")

        # limite de tentativas de senha
        m = re.search(r"-t\s+(\d+)", cmd)
        if any(x in low for x in ("hydra", "medusa", "patator")):
            if m and int(m.group(1)) > self.cfg.max_password_attempts:
                raise SafetyError(
                    f"limite de tentativas de senha excedido: {m.group(1)} > {self.cfg.max_password_attempts}"
                )

        # soft blocklist — confirmação humana salvo --yolo
        for tok in self.cfg.soft_blocklist:
            if tok.lower() in low:
                if self.yolo:
                    return
                if self.confirmer and self.confirmer(cmd, tok):
                    return
                raise NeedsHumanConfirmation(
                    f"comando perigoso requer confirmação: {tok}"
                )
