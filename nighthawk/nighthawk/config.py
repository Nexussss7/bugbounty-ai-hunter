"""Carregamento de configuração hierárquica.

Ordem de precedência (maior sobrescreve menor):
    1. CLI flags
    2. ./nighthawk.yaml no diretório de engajamento
    3. $NIGHTHAWK_CONFIG (se definido)
    4. config/default.yaml (bundled)
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config" / "default.yaml"


@dataclass
class LLMBackendConfig:
    type: str
    base_url: str | None = None
    base_url_env: str | None = None
    api_key_env: str | None = None
    model: str | None = None
    model_env: str | None = None
    model_default: str | None = None
    temperature: float = 0.2


@dataclass
class LLMConfig:
    backends: list[LLMBackendConfig] = field(default_factory=list)
    context_tokens: int = 8192
    max_output_tokens: int = 1024


@dataclass
class AgentConfig:
    max_steps: int = 120
    reflection_every: int = 5
    phases: list[str] = field(default_factory=lambda: ["recon", "enum", "scan", "web", "exploit", "report"])
    aggressiveness: int = 2
    dry_run: bool = False
    per_host_rate_limit: float = 10.0
    command_timeout_sec: int = 900
    parallelism: int = 1


@dataclass
class SafetyConfig:
    require_authorization_file: bool = True
    destructive_actions_require_human: bool = True
    max_password_attempts: int = 25
    hard_blocklist: list[str] = field(default_factory=list)
    soft_blocklist: list[str] = field(default_factory=list)


@dataclass
class PathsConfig:
    engagement_root: str = "."
    evidence_dir: str = "evidence"
    reports_dir: str = "reports"
    journal_path: str = ".nighthawk/journal.jsonl"
    db_path: str = ".nighthawk/memory.sqlite3"


@dataclass
class TUIConfig:
    theme: str = "dark"
    show_banner: bool = True


@dataclass
class Config:
    llm: LLMConfig = field(default_factory=LLMConfig)
    agent: AgentConfig = field(default_factory=AgentConfig)
    safety: SafetyConfig = field(default_factory=SafetyConfig)
    paths: PathsConfig = field(default_factory=PathsConfig)
    tui: TUIConfig = field(default_factory=TUIConfig)


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(engagement_dir: Path | None = None) -> Config:
    merged: dict[str, Any] = {}
    if DEFAULT_PATH.exists():
        merged = yaml.safe_load(DEFAULT_PATH.read_text()) or {}
    env_path = os.environ.get("NIGHTHAWK_CONFIG")
    if env_path and Path(env_path).exists():
        merged = _merge(merged, yaml.safe_load(Path(env_path).read_text()) or {})
    if engagement_dir:
        local = engagement_dir / "nighthawk.yaml"
        if local.exists():
            merged = _merge(merged, yaml.safe_load(local.read_text()) or {})

    llm_raw = merged.get("llm", {}) or {}
    llm = LLMConfig(
        backends=[LLMBackendConfig(**b) for b in llm_raw.get("backends", [])],
        context_tokens=llm_raw.get("context_tokens", 8192),
        max_output_tokens=llm_raw.get("max_output_tokens", 1024),
    )
    agent = AgentConfig(**(merged.get("agent", {}) or {}))
    safety = SafetyConfig(**(merged.get("safety", {}) or {}))
    paths = PathsConfig(**(merged.get("paths", {}) or {}))
    tui = TUIConfig(**(merged.get("tui", {}) or {}))
    return Config(llm=llm, agent=agent, safety=safety, paths=paths, tui=tui)
