"""Executor seguro de comandos.

Responsabilidades:
  * roda um comando em subprocess com timeout
  * aplica rate-limiting por host (best-effort)
  * grava stdout/stderr em arquivos de evidência
  * journaling estruturado em JSONL
  * nunca executa se o guarda de escopo ou o safety gate recusarem
"""
from __future__ import annotations

import asyncio
import json
import shlex
import shutil
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .config import AgentConfig, PathsConfig
from .safety import NeedsHumanConfirmation, SafetyError, SafetyGate
from .scope import ScopeError, ScopeGuard


@dataclass
class ExecResult:
    command: str
    returncode: int
    stdout: str
    stderr: str
    duration_s: float
    started_at: str
    ended_at: str
    evidence_path: Path | None = None
    timed_out: bool = False
    skipped: bool = False
    skip_reason: str = ""


@dataclass
class Executor:
    agent_cfg: AgentConfig
    paths_cfg: PathsConfig
    guard: ScopeGuard
    safety: SafetyGate
    engagement_dir: Path
    _last_hit: dict[str, float] = field(default_factory=dict)
    _step_counter: int = 0

    def __post_init__(self) -> None:
        (self.engagement_dir / self.paths_cfg.evidence_dir).mkdir(parents=True, exist_ok=True)
        journal = self.engagement_dir / self.paths_cfg.journal_path
        journal.parent.mkdir(parents=True, exist_ok=True)
        self._journal_path = journal

    # ---- journal ---- #

    def _journal(self, event: dict[str, Any]) -> None:
        event = {"ts": datetime.now(timezone.utc).isoformat(), **event}
        with self._journal_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(event, ensure_ascii=False) + "\n")

    # ---- helpers ---- #

    def _binary_exists(self, cmd: str) -> bool:
        parts = shlex.split(cmd, posix=True)
        if not parts:
            return False
        return shutil.which(parts[0]) is not None

    def _rate_limit(self, targets: list[str]) -> float:
        if not targets or self.agent_cfg.per_host_rate_limit <= 0:
            return 0.0
        interval = 1.0 / self.agent_cfg.per_host_rate_limit
        now = time.monotonic()
        wait = 0.0
        for t in targets:
            last = self._last_hit.get(t, 0.0)
            delta = now - last
            if delta < interval:
                wait = max(wait, interval - delta)
        if wait > 0:
            time.sleep(wait)
        now = time.monotonic()
        for t in targets:
            self._last_hit[t] = now
        return wait

    # ---- execução principal ---- #

    async def run(self, command: str) -> ExecResult:
        self._step_counter += 1
        step = self._step_counter
        started = datetime.now(timezone.utc)

        # 1. Escopo
        try:
            self.guard.check_command(command)
        except ScopeError as e:
            self._journal({"step": step, "command": command, "blocked": "scope", "reason": str(e)})
            return ExecResult(
                command=command, returncode=-1, stdout="", stderr=str(e),
                duration_s=0, started_at=started.isoformat(), ended_at=started.isoformat(),
                skipped=True, skip_reason=f"scope: {e}",
            )

        # 2. Safety
        try:
            self.safety.check(command)
        except SafetyError as e:
            self._journal({"step": step, "command": command, "blocked": "safety", "reason": str(e)})
            return ExecResult(
                command=command, returncode=-1, stdout="", stderr=str(e),
                duration_s=0, started_at=started.isoformat(), ended_at=started.isoformat(),
                skipped=True, skip_reason=f"safety: {e}",
            )
        except NeedsHumanConfirmation as e:
            self._journal({"step": step, "command": command, "blocked": "confirm", "reason": str(e)})
            return ExecResult(
                command=command, returncode=-1, stdout="", stderr=str(e),
                duration_s=0, started_at=started.isoformat(), ended_at=started.isoformat(),
                skipped=True, skip_reason=f"confirm: {e}",
            )

        # 3. Binário presente?
        if not self._binary_exists(command):
            return ExecResult(
                command=command, returncode=-1, stdout="", stderr="binário não encontrado",
                duration_s=0, started_at=started.isoformat(), ended_at=started.isoformat(),
                skipped=True, skip_reason="tool_missing",
            )

        # 4. Dry-run?
        if self.agent_cfg.dry_run:
            self._journal({"step": step, "command": command, "dry_run": True})
            return ExecResult(
                command=command, returncode=0, stdout="(dry-run)", stderr="",
                duration_s=0, started_at=started.isoformat(), ended_at=started.isoformat(),
                skipped=True, skip_reason="dry_run",
            )

        # 5. Rate-limiting
        self._rate_limit(self.guard.extract_targets(command))

        # 6. Executar
        t0 = time.monotonic()
        timed_out = False
        try:
            proc = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=str(self.engagement_dir),
            )
            try:
                stdout_b, stderr_b = await asyncio.wait_for(
                    proc.communicate(), timeout=self.agent_cfg.command_timeout_sec
                )
            except asyncio.TimeoutError:
                timed_out = True
                proc.kill()
                stdout_b, stderr_b = await proc.communicate()
            rc = proc.returncode or 0
            stdout = stdout_b.decode(errors="replace")
            stderr = stderr_b.decode(errors="replace")
        except Exception as e:  # noqa: BLE001
            rc = -1
            stdout, stderr = "", f"exec error: {e}"

        dur = time.monotonic() - t0
        ended = datetime.now(timezone.utc)

        # 7. Evidência
        ev = self.engagement_dir / self.paths_cfg.evidence_dir / f"{step:04d}.txt"
        ev.write_text(
            f"$ {command}\n"
            f"# rc={rc} duration={dur:.2f}s timed_out={timed_out}\n"
            f"--- STDOUT ---\n{stdout}\n"
            f"--- STDERR ---\n{stderr}\n",
            encoding="utf-8",
        )

        self._journal(
            {
                "step": step,
                "command": command,
                "rc": rc,
                "duration_s": dur,
                "timed_out": timed_out,
                "evidence": str(ev.relative_to(self.engagement_dir)),
            }
        )

        return ExecResult(
            command=command,
            returncode=rc,
            stdout=stdout,
            stderr=stderr,
            duration_s=dur,
            started_at=started.isoformat(),
            ended_at=ended.isoformat(),
            evidence_path=ev,
            timed_out=timed_out,
        )
