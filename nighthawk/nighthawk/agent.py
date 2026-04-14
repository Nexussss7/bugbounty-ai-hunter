"""Loop autônomo do agente NightHawk.

Fluxo resumido:
    init → while phase not done:
        plan  (LLM) → execute (sandbox) → analyze (LLM) → memorize
        a cada N passos: reflect (LLM) para possivelmente mudar de fase
    → report (gerador em inglês)

O agente é tolerante a falhas: se o LLM não responder JSON válido, ele
cai para uma fila determinística de comandos (tool registry) que
garante que algo útil sempre é executado — o usuário só precisa
fornecer o escopo.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

from .config import Config
from .executor import ExecResult, Executor
from .i18n import t
from .knowledge import cvss_from_severity, lookup
from .llm import LLMBackend, LLMMessage
from .memory import Finding, Memory
from .parsers import (
    parse_ffuf,
    parse_generic_hosts,
    parse_generic_urls,
    parse_httpx,
    parse_nmap,
    parse_nuclei,
    parse_subfinder_hosts,
)
from .prompts import (
    build_analyze_messages,
    build_plan_messages,
    build_reflect_messages,
    safe_json,
)
from .scope import Authorization, ScopeGuard
from .tools import ToolRegistry, default_registry


PhaseCallback = Callable[[str, str, dict[str, Any]], None]


@dataclass
class AgentState:
    phase: str
    step: int = 0
    steps_in_phase: int = 0
    findings_count: int = 0
    started_at: float = field(default_factory=time.monotonic)
    recent_steps: list[dict] = field(default_factory=list)
    seen_commands: set[str] = field(default_factory=set)


@dataclass
class Agent:
    cfg: Config
    auth: Authorization
    guard: ScopeGuard
    executor: Executor
    memory: Memory
    llm: LLMBackend | None
    registry: ToolRegistry
    goal: str
    engagement_dir: Path
    on_event: PhaseCallback | None = None

    def _emit(self, kind: str, phase: str, payload: dict) -> None:
        self.memory.log_event(phase, kind, payload)
        if self.on_event:
            self.on_event(kind, phase, payload)

    # ---------------- planning ---------------- #

    async def _plan_llm(self, state: AgentState) -> dict | None:
        if not self.llm:
            return None
        msgs = build_plan_messages(
            scope_in=self.auth.in_scope,
            scope_out=self.auth.out_of_scope,
            phase=state.phase,
            goal=self.goal,
            memory_summary=self.memory.summary(),
            recent_steps=state.recent_steps,
            tool_catalog=self.registry.render_prompt_catalog(self.cfg.agent.aggressiveness),
            aggressiveness=self.cfg.agent.aggressiveness,
        )
        try:
            resp = await self.llm.chat(
                messages=[LLMMessage(**m) for m in msgs],
                temperature=0.2,
                max_tokens=self.cfg.llm.max_output_tokens,
            )
        except Exception as e:
            self._emit("llm_error", state.phase, {"err": str(e)})
            return None
        parsed = safe_json(resp.content)
        if not parsed or "command" not in parsed:
            return None
        return parsed

    def _plan_deterministic(self, state: AgentState) -> dict | None:
        """Fila de ferramentas por fase, garante progresso mesmo sem LLM."""
        phase = state.phase
        tools = self.registry.by_phase(phase, self.cfg.agent.aggressiveness)
        if not tools:
            return None
        # alvos conhecidos
        hosts_rows = self.memory.conn.execute(
            "SELECT host FROM hosts ORDER BY host"
        ).fetchall()
        hosts = [r[0] for r in hosts_rows]
        web_rows = self.memory.conn.execute(
            "SELECT url FROM web_assets ORDER BY url"
        ).fetchall()
        urls = [r[0] for r in web_rows]

        # domínios seed = regras in-scope sem wildcard/cidr
        seeds = []
        for s in self.auth.in_scope:
            s = s.strip().lower()
            if s.startswith("*."):
                s = s[2:]
            if "/" in s:
                continue
            if "://" in s:
                from urllib.parse import urlparse
                p = urlparse(s)
                if p.hostname:
                    s = p.hostname
            if "." in s:
                seeds.append(s)
        seeds = sorted(set(seeds))

        def try_render(tool, subs):
            for tpl in tool.templates:
                try:
                    cmd = tpl.format(**subs)
                except KeyError:
                    continue
                if cmd in state.seen_commands:
                    continue
                return cmd
            return None

        for tool in tools:
            cmd = None
            if phase == "recon":
                for d in seeds:
                    cmd = try_render(tool, {"domain": d, "host": d, "url": f"https://{d}", "listfile": "hosts.txt", "term": d})
                    if cmd:
                        break
            elif phase == "enum":
                if tool.name == "httpx":
                    # Só faz sentido quando há lista de hosts.
                    list_file = self.engagement_dir / "hosts.txt"
                    if hosts:
                        list_file.write_text("\n".join(hosts) + "\n", encoding="utf-8")
                        cmd = try_render(tool, {"listfile": list_file.name})
                else:
                    for h in hosts or seeds:
                        cmd = try_render(tool, {"host": h, "domain": h, "url": f"https://{h}"})
                        if cmd:
                            break
            elif phase == "scan":
                for h in hosts or seeds:
                    cmd = try_render(tool, {"host": h})
                    if cmd:
                        break
            elif phase == "web":
                targets = urls or [f"https://{h}" for h in hosts] or [f"https://{s}" for s in seeds]
                for u in targets:
                    if tool.name == "nuclei" and len(targets) > 3:
                        list_file = self.engagement_dir / "urls.txt"
                        list_file.write_text("\n".join(targets) + "\n", encoding="utf-8")
                        cmd = try_render(tool, {"listfile": list_file.name, "url": u})
                    else:
                        cmd = try_render(tool, {"url": u})
                    if cmd:
                        break
            elif phase == "exploit":
                for f in self.memory.all_findings():
                    cmd = try_render(tool, {"term": f.title})
                    if cmd:
                        break
            if cmd:
                return {
                    "reasoning": f"deterministic {tool.name}",
                    "tool": tool.name,
                    "phase": phase,
                    "command": cmd,
                    "expected_output": tool.description,
                    "stop": False,
                }
        return None

    async def plan(self, state: AgentState) -> dict | None:
        plan = await self._plan_llm(state)
        if plan and plan.get("command") and plan.get("command") not in state.seen_commands:
            return plan
        return self._plan_deterministic(state)

    # ---------------- analyze ---------------- #

    async def analyze(self, state: AgentState, command: str, result: ExecResult) -> None:
        text = (result.stdout or "") + "\n" + (result.stderr or "")
        # 1) Parsers determinísticos — sempre rodam
        lower = command.lower()
        try:
            if "subfinder" in lower or "assetfinder" in lower or "amass" in lower:
                for h in parse_subfinder_hosts(result.stdout):
                    self.memory.upsert_host(h)
            if "nmap" in lower:
                for host in parse_nmap(result.stdout):
                    self.memory.upsert_host(host.host, ip=host.ip, os_guess=host.os_guess)
                    for p in host.ports:
                        self.memory.upsert_port(
                            host.host, p.port, p.protocol, p.service, p.product, p.version, p.banner
                        )
            if "httpx" in lower:
                for h in parse_httpx(result.stdout):
                    self.memory.upsert_web_asset(
                        h.url, h.status_code, h.title, h.server, h.tech, h.ip
                    )
            if "nuclei" in lower:
                for nf in parse_nuclei(result.stdout):
                    sev = nf.severity or "info"
                    vc = lookup(nf.template_id) or lookup(nf.name) or None
                    cvss = vc.default_cvss if vc else cvss_from_severity(sev)
                    fin = Finding(
                        title=nf.name or nf.template_id or "Nuclei finding",
                        severity=sev,
                        asset=nf.url,
                        description=nf.description or nf.name,
                        evidence=f"template {nf.template_id}; matcher {nf.matcher_name}",
                        reproduction=f"nuclei -u {nf.url} -t {nf.template_id}",
                        remediation=(vc.remediation_en if vc else "See vendor advisories."),
                        cvss=cvss,
                        category=(vc.key if vc else "other"),
                        cwe=(vc.cwe if vc else ""),
                        cve=",".join(nf.cve),
                        tags=list(nf.tags),
                    )
                    if self.memory.add_finding(fin):
                        state.findings_count += 1
                        self._emit("finding", state.phase, {"title": fin.title, "severity": sev})
            if "ffuf" in lower:
                for r in parse_ffuf(result.stdout):
                    if r.status and r.status < 500:
                        self.memory.upsert_path(r.url.rsplit("/", 1)[0], r.url, r.status, r.length)
            # sempre enriquece hosts/urls do texto livre
            for h in parse_generic_hosts(text):
                if self.guard.host_in_scope(h):
                    self.memory.upsert_host(h)
            for u in parse_generic_urls(text):
                from urllib.parse import urlparse
                host = urlparse(u).hostname
                if host and self.guard.host_in_scope(host):
                    self.memory.upsert_web_asset(u)
        except Exception as e:  # noqa: BLE001
            self._emit("parser_error", state.phase, {"err": str(e)})

        # 2) LLM — extrai achados semânticos se disponível
        if self.llm and text.strip():
            try:
                msgs = build_analyze_messages(command=command, output=text)
                resp = await self.llm.chat(
                    messages=[LLMMessage(**m) for m in msgs],
                    temperature=0.0,
                    max_tokens=self.cfg.llm.max_output_tokens,
                )
                parsed = safe_json(resp.content) or {}
                for h in parsed.get("new_hosts", []) or []:
                    if self.guard.host_in_scope(h):
                        self.memory.upsert_host(h.lower())
                for u in parsed.get("new_urls", []) or []:
                    from urllib.parse import urlparse
                    host = urlparse(u).hostname
                    if host and self.guard.host_in_scope(host):
                        self.memory.upsert_web_asset(u)
                for p in parsed.get("new_ports", []) or []:
                    if "host" in p and "port" in p and self.guard.host_in_scope(str(p["host"])):
                        self.memory.upsert_port(str(p["host"]), int(p["port"]), "tcp", str(p.get("service", "")))
                for f in parsed.get("findings", []) or []:
                    cat = str(f.get("category", "other"))
                    vc = lookup(cat)
                    sev = str(f.get("severity", "info")).lower()
                    fin = Finding(
                        title=str(f.get("title", "Finding")),
                        severity=sev,
                        asset=str(f.get("asset", "")),
                        description=str(f.get("description", "")),
                        evidence=str(f.get("evidence", "")),
                        reproduction=str(f.get("reproduction", "")),
                        remediation=str(f.get("remediation", (vc.remediation_en if vc else ""))),
                        cvss=float(f.get("cvss") or (vc.default_cvss if vc else cvss_from_severity(sev))),
                        category=cat,
                        cwe=str(f.get("cwe", (vc.cwe if vc else ""))),
                    )
                    if fin.asset and self.guard.host_in_scope(_host_of(fin.asset)):
                        if self.memory.add_finding(fin):
                            state.findings_count += 1
                            self._emit("finding", state.phase, {"title": fin.title, "severity": sev})
            except Exception as e:  # noqa: BLE001
                self._emit("llm_error", state.phase, {"err": str(e), "where": "analyze"})

    # ---------------- reflection ---------------- #

    async def reflect(self, state: AgentState) -> str | None:
        if not self.llm:
            return None
        try:
            msgs = build_reflect_messages(
                phase=state.phase,
                memory_summary=self.memory.summary(),
                recent_steps=state.recent_steps,
            )
            resp = await self.llm.chat(
                messages=[LLMMessage(**m) for m in msgs],
                temperature=0.1,
                max_tokens=256,
            )
            parsed = safe_json(resp.content) or {}
            return parsed.get("change_phase_to") or None
        except Exception:
            return None

    # ---------------- main loop ---------------- #

    async def run(self) -> None:
        phases = list(self.cfg.agent.phases)
        if "report" not in phases:
            phases.append("report")
        for seed in _seeds_from_scope(self.auth.in_scope):
            self.memory.upsert_host(seed)

        state = AgentState(phase=phases[0])
        self._emit("start", state.phase, {"goal": self.goal})
        phase_idx = 0

        while phase_idx < len(phases):
            state.phase = phases[phase_idx]
            state.steps_in_phase = 0
            self._emit("phase_start", state.phase, {})

            while state.step < self.cfg.agent.max_steps:
                # plano
                plan = await self.plan(state)
                if not plan:
                    self._emit("phase_no_plan", state.phase, {})
                    break
                cmd = plan["command"].strip()
                if cmd in state.seen_commands:
                    # evita loops
                    break
                state.seen_commands.add(cmd)
                state.step += 1
                state.steps_in_phase += 1

                self._emit("plan", state.phase, {
                    "i": state.step, "command": cmd,
                    "tool": plan.get("tool"), "reasoning": plan.get("reasoning", ""),
                })

                result = await self.executor.run(cmd)
                self._emit("exec", state.phase, {
                    "rc": result.returncode,
                    "skipped": result.skipped,
                    "skip_reason": result.skip_reason,
                    "duration_s": round(result.duration_s, 2),
                })

                state.recent_steps.append({
                    "i": state.step,
                    "phase": state.phase,
                    "cmd": cmd[:200],
                    "rc": result.returncode,
                    "skipped": result.skipped,
                    "skip_reason": result.skip_reason,
                })
                state.recent_steps = state.recent_steps[-32:]

                if not result.skipped:
                    await self.analyze(state, cmd, result)

                if plan.get("stop"):
                    break

                if state.steps_in_phase % max(1, self.cfg.agent.reflection_every) == 0:
                    new_phase = await self.reflect(state)
                    if new_phase and new_phase in phases and new_phase != state.phase:
                        self._emit("reflect_change_phase", state.phase, {"to": new_phase})
                        state.phase = new_phase
                        phase_idx = phases.index(new_phase)
                        state.steps_in_phase = 0
                        continue

            self._emit("phase_end", state.phase, {
                "steps": state.steps_in_phase,
                "findings": state.findings_count,
            })
            phase_idx += 1

        self._emit("done", "report", {
            "total_steps": state.step,
            "findings": state.findings_count,
            "elapsed_s": round(time.monotonic() - state.started_at, 1),
        })


# -------------- helpers -------------- #


def _seeds_from_scope(rules: list[str]) -> list[str]:
    out: list[str] = []
    for r in rules:
        r = r.strip().lower()
        if not r or "/" in r:
            continue
        if r.startswith("*."):
            out.append(r[2:])
            continue
        if "://" in r:
            from urllib.parse import urlparse
            h = urlparse(r).hostname
            if h:
                out.append(h)
            continue
        if "." in r:
            out.append(r)
    return sorted(set(out))


def _host_of(asset: str) -> str:
    if not asset:
        return ""
    if "://" in asset:
        from urllib.parse import urlparse
        return (urlparse(asset).hostname or "").lower()
    return asset.lower()
