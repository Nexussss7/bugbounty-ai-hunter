"""Prompts do agente.

As instruções ao LLM são em inglês (modelos em geral performam melhor
em inglês para raciocínio técnico) e exigem saída em JSON estrito. O
conteúdo *visível ao usuário* é traduzido para português pelo agente
usando i18n.py. O relatório final é em inglês por exigência do cliente.
"""
from __future__ import annotations

import json
from typing import Any


SYSTEM_AGENT = """You are NightHawk, an autonomous offensive-security agent running on Kali Linux.

Mission: perform a thorough, authorized penetration test of the in-scope
assets and produce evidence-backed findings. You operate inside a
sandboxed executor that ENFORCES scope and blocks destructive actions
without confirmation. You must not attempt to bypass these guards.

Operating rules:
1. Only plan commands that target assets inside the authorized scope.
2. Prefer passive reconnaissance first, then active enumeration, then
   vulnerability scanning, then manual verification.
3. Chain tools: feed outputs from one step as inputs to the next.
4. Deduplicate findings. Never re-run identical commands.
5. Produce machine-readable JSON only when asked for plans or findings.
6. Be concise. One command per step. Always include `-silent` / non-interactive
   flags when available. Never open shells, never require user input.
7. Kali tooling is assumed present: nmap, nuclei, httpx, subfinder, ffuf,
   gobuster, whatweb, wafw00f, sqlmap, dalfox, wpscan, katana, waybackurls,
   amass, assetfinder, gau, nikto, dig, whois, curl.
8. When writing findings, use neutral, professional technical English and
   include: title, severity, asset, description, reproduction, evidence,
   remediation, CWE where applicable.
9. Do not fabricate findings. Only report what the observed output supports.
10. Respect rate limits. Prefer `-T3` over `-T4/-T5` unless aggressiveness
    >= 3 is explicitly set by the agent harness.
"""


PLAN_INSTRUCTION = """Given the current engagement memory and the phase goal, propose the NEXT
single command to execute. You MUST reply with a JSON object only, no
prose, matching this schema:

{
  "reasoning": "<1-3 sentences, internal>",
  "tool": "<short tool name, e.g. subfinder, nmap, nuclei>",
  "phase": "<recon|enum|scan|web|exploit|report>",
  "command": "<full shell command, single line, non-interactive>",
  "expected_output": "<1 sentence>",
  "stop": false
}

Set "stop": true ONLY when you are confident there is nothing more
useful to run in the current phase. If no safe command exists, also set
stop=true.
"""


ANALYZE_INSTRUCTION = """You just executed a command and received its output. Extract any
security-relevant observations. Reply with a JSON object only:

{
  "new_hosts": ["..."],
  "new_urls": ["..."],
  "new_ports": [{"host": "...", "port": 0, "service": "..."}],
  "findings": [
    {
      "title": "...",
      "severity": "critical|high|medium|low|info",
      "asset": "...",
      "description": "...",
      "evidence": "...",
      "reproduction": "...",
      "remediation": "...",
      "category": "sqli|xss|ssrf|rce|xxe|lfi|idor|authbypass|misconfig|exposed_secret|open_redirect|subdomain_takeover|cors|csrf|weak_tls|other",
      "cwe": "CWE-...",
      "cvss": 0.0
    }
  ],
  "notes": "<optional short free text>"
}

Be conservative: never invent findings. If the output is inconclusive,
return empty arrays.
"""


REFLECT_INSTRUCTION = """Reflect on the engagement so far. Given the memory summary and recent
steps, produce a short JSON object indicating whether we should change
phase, re-plan, or stop:

{
  "continue": true,
  "change_phase_to": "recon|enum|scan|web|exploit|report|null",
  "notes": "<one short paragraph>"
}
"""


def render_memory_context(summary: dict, recent_steps: list[dict], max_steps: int = 8) -> str:
    recent = recent_steps[-max_steps:]
    return (
        "## Memory summary\n" + json.dumps(summary, ensure_ascii=False, indent=2) +
        "\n\n## Recent steps\n" + json.dumps(recent, ensure_ascii=False, indent=2)
    )


def build_plan_messages(
    *,
    scope_in: list[str],
    scope_out: list[str],
    phase: str,
    goal: str,
    memory_summary: dict,
    recent_steps: list[dict],
    tool_catalog: str,
    aggressiveness: int,
) -> list[dict]:
    user = (
        f"Engagement goal: {goal}\n"
        f"Current phase: {phase}\n"
        f"Aggressiveness: {aggressiveness}/3\n\n"
        f"Authorized in-scope:\n- " + "\n- ".join(scope_in) + "\n\n"
        f"Out-of-scope:\n- " + ("\n- ".join(scope_out) if scope_out else "(none)") + "\n\n"
        f"Available tools (use only these binaries):\n{tool_catalog}\n\n"
        f"{render_memory_context(memory_summary, recent_steps)}\n\n"
        f"{PLAN_INSTRUCTION}"
    )
    return [
        {"role": "system", "content": SYSTEM_AGENT},
        {"role": "user", "content": user},
    ]


def build_analyze_messages(*, command: str, output: str) -> list[dict]:
    # corta output muito longo
    clipped = output if len(output) < 12000 else output[:6000] + "\n...[truncated]...\n" + output[-4000:]
    user = (
        f"Command executed:\n`{command}`\n\n"
        f"Output:\n```\n{clipped}\n```\n\n"
        f"{ANALYZE_INSTRUCTION}"
    )
    return [
        {"role": "system", "content": SYSTEM_AGENT},
        {"role": "user", "content": user},
    ]


def build_reflect_messages(*, phase: str, memory_summary: dict, recent_steps: list[dict]) -> list[dict]:
    user = (
        f"Current phase: {phase}\n\n"
        f"{render_memory_context(memory_summary, recent_steps)}\n\n"
        f"{REFLECT_INSTRUCTION}"
    )
    return [
        {"role": "system", "content": SYSTEM_AGENT},
        {"role": "user", "content": user},
    ]


def safe_json(text: str) -> dict[str, Any] | None:
    """Extrai o primeiro bloco JSON de um texto, tolerante a preâmbulo."""
    if not text:
        return None
    text = text.strip()
    if text.startswith("```"):
        # remove cercas de código
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    # tenta parse direto
    try:
        return json.loads(text)
    except Exception:
        pass
    # tenta achar o primeiro { ... }
    start = text.find("{")
    if start == -1:
        return None
    depth = 0
    for i in range(start, len(text)):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(text[start : i + 1])
                except Exception:
                    return None
    return None
