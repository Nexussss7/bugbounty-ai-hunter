"""Interface de terminal rica em português (Rich).

Mostra:
    * banner + status de custo (US$ 0,00 no backend local)
    * escopo autorizado
    * fase atual, passos executados
    * últimos comandos
    * tabela de achados com severidade
"""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from rich.console import Console
from rich.layout import Layout
from rich.live import Live
from rich.panel import Panel
from rich.progress import BarColumn, Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.text import Text

from .i18n import t


SEV_STYLE = {
    "critical": "bold white on red",
    "high": "bold red",
    "medium": "yellow",
    "low": "cyan",
    "info": "dim",
}


@dataclass
class TUIState:
    backend: str = "-"
    model: str = "-"
    phase: str = "-"
    step: int = 0
    max_steps: int = 0
    org: str = "-"
    in_scope: list[str] = field(default_factory=list)
    out_scope: list[str] = field(default_factory=list)
    recent: deque = field(default_factory=lambda: deque(maxlen=10))
    findings: list[dict] = field(default_factory=list)
    cost_usd: float = 0.0
    started_at: datetime = field(default_factory=datetime.utcnow)


class NightHawkTUI:
    def __init__(self) -> None:
        self.console = Console()
        self.state = TUIState()
        self._live: Live | None = None

    # ---- factory de painéis ---- #

    def _banner(self) -> Panel:
        txt = Text()
        txt.append("  NightHawk  ", style="bold green on black")
        txt.append("  ")
        txt.append(t("banner"), style="bold")
        txt.append("\n  ")
        txt.append(f"backend: {self.state.backend}/{self.state.model}  ", style="cyan")
        cost = f"US$ {self.state.cost_usd:.2f}"
        txt.append(f"{t('cost_free') if self.state.cost_usd == 0.0 else cost}", style="green")
        return Panel(txt, border_style="green")

    def _scope_panel(self) -> Panel:
        tbl = Table.grid(padding=(0, 1))
        tbl.add_column(justify="left")
        tbl.add_row(Text(t("scope_in", n=len(self.state.in_scope)), style="bold green"))
        for s in self.state.in_scope[:8]:
            tbl.add_row(Text(f"  + {s}", style="green"))
        if len(self.state.in_scope) > 8:
            tbl.add_row(Text(f"  ... (+{len(self.state.in_scope) - 8})", style="dim"))
        tbl.add_row(Text(t("scope_out", n=len(self.state.out_scope)), style="bold red"))
        for s in self.state.out_scope[:4]:
            tbl.add_row(Text(f"  - {s}", style="red"))
        return Panel(tbl, title=f"[bold]{self.state.org}[/bold]", border_style="blue")

    def _status_panel(self) -> Panel:
        elapsed = (datetime.utcnow() - self.state.started_at).total_seconds()
        mins = int(elapsed // 60)
        secs = int(elapsed % 60)
        tbl = Table.grid(padding=(0, 1))
        tbl.add_column()
        tbl.add_row(Text(f"fase: {self.state.phase}", style="bold yellow"))
        tbl.add_row(Text(
            t("step", i=self.state.step, n=self.state.max_steps or "∞"),
            style="white",
        ))
        tbl.add_row(Text(f"tempo: {mins:02d}:{secs:02d}", style="dim"))
        return Panel(tbl, title="status", border_style="yellow")

    def _recent_panel(self) -> Panel:
        tbl = Table(show_header=True, header_style="bold", expand=True)
        tbl.add_column("#", width=4)
        tbl.add_column("fase", width=8)
        tbl.add_column("comando")
        for entry in self.state.recent:
            tbl.add_row(str(entry.get("i", "")), entry.get("phase", ""), entry.get("cmd", ""))
        return Panel(tbl, title="últimos comandos", border_style="cyan")

    def _findings_panel(self) -> Panel:
        tbl = Table(show_header=True, header_style="bold", expand=True)
        tbl.add_column("sev", width=10)
        tbl.add_column("título")
        tbl.add_column("alvo", width=30)
        # mostra os mais críticos primeiro
        order = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
        items = sorted(self.state.findings, key=lambda f: order.get(f.get("severity", "info"), 9))
        for f in items[:12]:
            sev = f.get("severity", "info")
            tbl.add_row(
                Text(sev.upper(), style=SEV_STYLE.get(sev, "white")),
                f.get("title", ""),
                f.get("asset", ""),
            )
        if not items:
            tbl.add_row(Text("(nenhum ainda)", style="dim"), "", "")
        return Panel(tbl, title="achados", border_style="magenta")

    def _layout(self) -> Layout:
        lay = Layout()
        lay.split_column(
            Layout(self._banner(), size=4, name="banner"),
            Layout(name="body"),
        )
        body = lay["body"]
        body.split_row(
            Layout(name="left"),
            Layout(name="right", ratio=2),
        )
        body["left"].split_column(
            Layout(self._scope_panel(), name="scope"),
            Layout(self._status_panel(), size=7, name="status"),
        )
        body["right"].split_column(
            Layout(self._findings_panel(), name="findings"),
            Layout(self._recent_panel(), name="recent"),
        )
        return lay

    # ---- ciclo de vida ---- #

    def start(self) -> None:
        self._live = Live(self._layout(), console=self.console, refresh_per_second=4, screen=False)
        self._live.start()

    def stop(self) -> None:
        if self._live:
            self._live.stop()
            self._live = None

    def refresh(self) -> None:
        if self._live:
            self._live.update(self._layout())

    # ---- atualização a partir de eventos do agente ---- #

    def on_event(self, kind: str, phase: str, payload: dict) -> None:
        self.state.phase = phase
        if kind == "plan":
            self.state.step = payload.get("i", self.state.step)
            self.state.recent.append({
                "i": payload.get("i"),
                "phase": phase,
                "cmd": (payload.get("command") or "")[:80],
            })
        elif kind == "finding":
            self.state.findings.append({
                "severity": payload.get("severity", "info"),
                "title": payload.get("title", ""),
                "asset": payload.get("asset", ""),
            })
        self.refresh()

    def message(self, msg: str, style: str = "white") -> None:
        self.console.print(msg, style=style)
