"""Gerador de relatório profissional.

OBSERVAÇÃO IMPORTANTE:
    O conteúdo do relatório é 100% em INGLÊS por exigência do cliente.
    Somente a TUI/CLI falam português.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .memory import Finding, Memory
from .scope import Authorization


SEV_ORDER = ["critical", "high", "medium", "low", "info", "unknown"]
SEV_LABEL = {
    "critical": "Critical",
    "high": "High",
    "medium": "Medium",
    "low": "Low",
    "info": "Informational",
    "unknown": "Unknown",
}


def _badge(sev: str) -> str:
    return f"![{SEV_LABEL.get(sev, sev)}](https://img.shields.io/badge/severity-{sev}-{_color(sev)})"


def _color(sev: str) -> str:
    return {
        "critical": "red",
        "high": "orange",
        "medium": "yellow",
        "low": "blue",
        "info": "lightgrey",
    }.get(sev, "lightgrey")


@dataclass
class ReportOptions:
    title: str = "Penetration Test Report"
    classification: str = "CONFIDENTIAL"


class MarkdownReporter:
    def __init__(self, memory: Memory, auth: Authorization, opts: ReportOptions | None = None):
        self.memory = memory
        self.auth = auth
        self.opts = opts or ReportOptions()

    # ---- sections ---- #

    def header(self) -> str:
        now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%MZ")
        return (
            f"# {self.opts.title}\n"
            f"**Classification:** {self.opts.classification}  \n"
            f"**Engagement ID:** `{self.auth.engagement_id}`  \n"
            f"**Organization:** {self.auth.organization}  \n"
            f"**Tester:** {self.auth.tester_name}  \n"
            f"**Contact:** {self.auth.contact}  \n"
            f"**Window:** {self.auth.starts_at.isoformat()} — {self.auth.ends_at.isoformat()}  \n"
            f"**Generated at:** {now}\n\n"
            "> Produced by NightHawk — Autonomous Offensive Security Agent.\n"
        )

    def executive_summary(self, findings: list[Finding], summary: dict) -> str:
        by_sev = summary.get("findings_by_severity") or {}
        total = summary.get("findings_total") or 0
        highest = next((s for s in SEV_ORDER if by_sev.get(s)), "info")
        narrative = (
            f"During this engagement, NightHawk autonomously performed "
            f"reconnaissance, enumeration, vulnerability scanning, and "
            f"targeted verification against the authorized scope. A total "
            f"of **{total} unique findings** were identified across "
            f"**{summary.get('hosts', 0)} hosts** and "
            f"**{summary.get('web_assets', 0)} web assets**. "
            f"The highest observed severity was **{SEV_LABEL.get(highest, highest)}**."
        )
        table_rows = "\n".join(
            f"| {SEV_LABEL[s]} | {by_sev.get(s, 0)} |" for s in SEV_ORDER if s != "unknown"
        )
        return (
            "## Executive Summary\n\n"
            f"{narrative}\n\n"
            "| Severity | Count |\n|---|---|\n" + table_rows + "\n"
        )

    def scope(self) -> str:
        ins = "\n".join(f"- `{x}`" for x in self.auth.in_scope) or "- (none)"
        outs = "\n".join(f"- `{x}`" for x in self.auth.out_of_scope) or "- (none)"
        return (
            "## Scope\n\n"
            "### In-Scope\n" + ins + "\n\n"
            "### Out-of-Scope\n" + outs + "\n"
        )

    def methodology(self) -> str:
        return (
            "## Methodology\n\n"
            "NightHawk followed a phased, evidence-driven approach consistent "
            "with the OWASP Testing Guide and PTES:\n\n"
            "1. **Passive Reconnaissance** — subdomain discovery, DNS records, "
            "archived URLs, and technology fingerprints gathered without "
            "directly touching the target.\n"
            "2. **Active Enumeration** — live host probing, service detection, "
            "title/technology identification.\n"
            "3. **Service & Port Scanning** — port discovery and banner grabbing.\n"
            "4. **Web Vulnerability Assessment** — template-driven scanning, "
            "content discovery, and targeted checks for OWASP Top 10 classes.\n"
            "5. **Verification** — manual-style chained commands on promising "
            "leads to reduce false positives.\n"
            "6. **Reporting** — this document, generated from structured "
            "memory of the engagement.\n\n"
            "Every executed command was journaled with its output and is "
            "reproducible from the evidence directory.\n"
        )

    def findings_section(self, findings: list[Finding]) -> str:
        if not findings:
            return "## Findings\n\nNo vulnerabilities were identified during this engagement.\n"
        # agrupa por severidade
        by_sev: dict[str, list[Finding]] = {}
        for f in findings:
            by_sev.setdefault(f.severity.lower(), []).append(f)
        out = ["## Findings\n"]
        for sev in SEV_ORDER:
            group = by_sev.get(sev)
            if not group:
                continue
            out.append(f"### {SEV_LABEL[sev]} ({len(group)})\n")
            for i, f in enumerate(group, 1):
                out.append(self._render_finding(i, f))
        return "\n".join(out)

    def _render_finding(self, index: int, f: Finding) -> str:
        return (
            f"#### {index}. {f.title}\n\n"
            f"{_badge(f.severity)}  \n"
            f"**Asset:** `{f.asset}`  \n"
            f"**CVSS v3.1 (estimated):** `{f.cvss:.1f}`  \n"
            f"{'**CWE:** ' + f.cwe + '  ' if f.cwe else ''}\n"
            f"{'**CVE:** ' + f.cve + '  ' if f.cve else ''}\n\n"
            f"**Description**\n\n{f.description or '_Not provided._'}\n\n"
            f"**Evidence**\n\n```\n{f.evidence or '(see evidence/ directory)'}\n```\n\n"
            f"**Reproduction**\n\n```bash\n{f.reproduction or '(see journal)'}\n```\n\n"
            f"**Remediation**\n\n{f.remediation or '_Not provided._'}\n\n"
            "---\n"
        )

    def timeline(self) -> str:
        rows = self.memory.conn.execute(
            "SELECT ts, phase, kind FROM events ORDER BY id ASC LIMIT 500"
        ).fetchall()
        if not rows:
            return ""
        lines = ["## Timeline\n\n", "| Timestamp | Phase | Event |\n|---|---|---|"]
        for ts, phase, kind in rows:
            lines.append(f"| `{ts}` | `{phase}` | `{kind}` |")
        return "\n".join(lines) + "\n"

    def appendix_assets(self) -> str:
        hosts = self.memory.conn.execute(
            "SELECT host, ip, os_guess FROM hosts ORDER BY host"
        ).fetchall()
        ports = self.memory.conn.execute(
            "SELECT host, port, proto, service, product, version FROM ports ORDER BY host, port"
        ).fetchall()
        web = self.memory.conn.execute(
            "SELECT url, status_code, title, server, tech FROM web_assets ORDER BY url"
        ).fetchall()
        out = ["## Appendix A — Discovered Assets\n"]
        if hosts:
            out.append("### Hosts\n\n| Host | IP | OS guess |\n|---|---|---|")
            for h, ip, os_ in hosts:
                out.append(f"| `{h}` | `{ip or ''}` | `{os_ or ''}` |")
            out.append("")
        if ports:
            out.append("### Open Ports\n\n| Host | Port | Proto | Service | Product | Version |\n|---|---|---|---|---|---|")
            for h, p, pr, s, prod, v in ports:
                out.append(f"| `{h}` | {p} | {pr} | `{s or ''}` | `{prod or ''}` | `{v or ''}` |")
            out.append("")
        if web:
            out.append("### Web Assets\n\n| URL | Status | Title | Server | Tech |\n|---|---|---|---|---|")
            for url, sc, title, server, tech in web:
                t_short = (title or "")[:40].replace("|", "\\|")
                out.append(f"| `{url}` | {sc} | {t_short} | `{server or ''}` | `{tech or ''}` |")
            out.append("")
        return "\n".join(out)

    # ---- entry point ---- #

    def render(self) -> str:
        findings = self.memory.all_findings()
        summary = self.memory.summary()
        parts = [
            self.header(),
            self.executive_summary(findings, summary),
            self.scope(),
            self.methodology(),
            self.findings_section(findings),
            self.appendix_assets(),
            self.timeline(),
            "## Disclaimer\n\nThis report reflects the state of the target at the "
            "time of testing. Findings are classified using the CVSS v3.1 framework. "
            "Remediation guidance is provided in good faith but must be validated "
            "against the organization's architecture.\n",
        ]
        return "\n".join(p for p in parts if p)


def write_report(memory: Memory, auth: Authorization, dest: Path, title: str | None = None) -> Path:
    reporter = MarkdownReporter(memory, auth, ReportOptions(title=title or "Penetration Test Report"))
    text = reporter.render()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    return dest
