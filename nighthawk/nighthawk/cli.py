"""Interface de linha de comando do NightHawk (em português).

Usuário informa apenas o escopo autorizado. O agente cuida do resto.
"""
from __future__ import annotations

import asyncio
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console

from . import __version__
from .agent import Agent
from .config import load_config
from .executor import Executor
from .i18n import t
from .llm import build_llm
from .memory import Memory
from .reporting import write_report
from .safety import SafetyGate
from .scope import Authorization, ScopeGuard, guard_from_auth
from .tools import default_registry
from .tui import NightHawkTUI


app = typer.Typer(
    add_completion=False,
    help="NightHawk — agente autônomo de pentest para Kali Linux (gratuito, local).",
    no_args_is_help=True,
)
console = Console()


# -------------------------- init -------------------------- #


AUTH_TEMPLATE = """# NightHawk — arquivo de autorização assinado
# Preencha tudo antes de rodar. Sem este arquivo o agente NÃO executa.

organization: "ACME Corporation"
contact: "seguranca@acme.example"
tester_name: "Seu Nome"
engagement_id: "ACME-2026-01"
starts_at: "{starts_at}"
ends_at:   "{ends_at}"

# Alvos autorizados. Exemplos:
#   - exemplo.com
#   - "*.exemplo.com"
#   - https://app.exemplo.com
#   - 10.10.0.0/24
in_scope:
  - "*.exemplo.com"
  - "exemplo.com"

out_of_scope:
  - "admin.exemplo.com"
  - "payments.exemplo.com"

# Assinatura: marque True somente depois de ler e concordar com o escopo.
signed: false
signature_note: "Assinado pelo responsável de segurança."
"""


CONFIG_TEMPLATE = """# Overrides de configuração deste engajamento.
# Qualquer chave do config/default.yaml pode ser sobrescrita aqui.

agent:
  max_steps: 120
  aggressiveness: 2
  phases: [recon, enum, scan, web, report]
"""


@app.command("init", help=t("init_help"))
def init_cmd(name: str = typer.Argument(..., help="Nome do engajamento (diretório)")) -> None:
    path = Path(name).resolve()
    if path.exists():
        console.print(f"[red]{t('init_exists', path=path)}[/red]")
        raise typer.Exit(code=1)
    path.mkdir(parents=True)
    (path / "evidence").mkdir()
    (path / "reports").mkdir()
    (path / ".nighthawk").mkdir()
    starts = datetime.now(timezone.utc).replace(microsecond=0)
    ends = starts + timedelta(days=14)
    (path / "authorization.yaml").write_text(
        AUTH_TEMPLATE.format(starts_at=starts.isoformat(), ends_at=ends.isoformat()),
        encoding="utf-8",
    )
    (path / "nighthawk.yaml").write_text(CONFIG_TEMPLATE, encoding="utf-8")
    (path / "README.md").write_text(
        f"# {name}\n\nEngajamento NightHawk. Edite `authorization.yaml` antes de executar.\n",
        encoding="utf-8",
    )
    console.print(f"[green]{t('init_ok', name=name, path=path)}[/green]")


# -------------------------- run -------------------------- #


@app.command("run", help=t("run_help"))
def run_cmd(
    goal: str = typer.Option(
        "Find impactful web and infrastructure vulnerabilities across the authorized scope.",
        "--goal",
        help="Objetivo livre do engajamento (enviado ao agente).",
    ),
    engagement: Path = typer.Option(Path("."), "--engagement", "-e", help="Diretório do engajamento."),
    dry_run: bool = typer.Option(False, "--dry-run", help="Apenas planeja, sem executar."),
    yolo: bool = typer.Option(False, "--yolo", help="Ignora confirmação de ações soft-blocklisted."),
    aggressiveness: Optional[int] = typer.Option(None, "--aggressiveness", "-a", min=1, max=3),
    max_steps: Optional[int] = typer.Option(None, "--max-steps"),
    no_tui: bool = typer.Option(False, "--no-tui", help="Desabilita a TUI (útil em CI)."),
) -> None:
    engagement = engagement.resolve()
    if not engagement.exists():
        console.print(f"[red]diretório inexistente: {engagement}[/red]")
        raise typer.Exit(code=1)

    # 1. Configuração
    cfg = load_config(engagement)
    if dry_run:
        cfg.agent.dry_run = True
    if aggressiveness:
        cfg.agent.aggressiveness = aggressiveness
    if max_steps:
        cfg.agent.max_steps = max_steps

    # 2. Autorização
    auth_path = engagement / "authorization.yaml"
    if not auth_path.exists():
        console.print(f"[red]{t('auth_required')}[/red]")
        raise typer.Exit(code=2)
    try:
        auth = Authorization.load(auth_path)
    except Exception as e:  # noqa: BLE001
        console.print(f"[red]{t('auth_required')}: {e}[/red]")
        raise typer.Exit(code=2)
    if not auth.signed:
        console.print(f"[red]{t('auth_required')}[/red]")
        raise typer.Exit(code=2)
    if not auth.active():
        console.print(f"[red]{t('auth_expired')}[/red]")
        raise typer.Exit(code=2)
    console.print(f"[green]{t('auth_ok', org=auth.organization)}[/green]")

    # 3. Guarda, safety, memória, executor
    guard = guard_from_auth(auth)
    safety = SafetyGate(cfg=cfg.safety, yolo=yolo)
    memory = Memory(engagement / cfg.paths.db_path)
    executor = Executor(
        agent_cfg=cfg.agent,
        paths_cfg=cfg.paths,
        guard=guard,
        safety=safety,
        engagement_dir=engagement,
    )

    # 4. LLM (cost=0 first)
    console.print(f"[cyan]{t('llm_probe')}[/cyan]")
    llm = asyncio.run(build_llm(cfg.llm))
    if llm:
        console.print(f"[green]{t('llm_ok', backend=llm.name, model=llm.model)}[/green]")
    else:
        console.print(f"[yellow]{t('llm_none')}[/yellow]")

    # 5. Kali check
    if shutil.which("nmap") is None:
        console.print(f"[yellow]{t('not_kali_warn')}[/yellow]")

    # 6. TUI + agente
    tui = NightHawkTUI() if not no_tui else None
    if tui:
        tui.state.backend = llm.name if llm else "none"
        tui.state.model = llm.model if llm else "deterministic"
        tui.state.org = auth.organization
        tui.state.in_scope = auth.in_scope
        tui.state.out_scope = auth.out_of_scope
        tui.state.max_steps = cfg.agent.max_steps
        tui.start()

    registry = default_registry()
    agent = Agent(
        cfg=cfg,
        auth=auth,
        guard=guard,
        executor=executor,
        memory=memory,
        llm=llm,
        registry=registry,
        goal=goal,
        engagement_dir=engagement,
        on_event=(tui.on_event if tui else None),
    )

    try:
        asyncio.run(agent.run())
    finally:
        if tui:
            tui.stop()

    # 7. Relatório em inglês
    console.print(f"[cyan]{t('report_generating')}[/cyan]")
    stamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    rp = engagement / cfg.paths.reports_dir / f"nighthawk-report-{stamp}.md"
    write_report(memory, auth, rp)
    console.print(f"[green]{t('report_written', path=rp)}[/green]")

    summary = memory.summary()
    total = summary.get("findings_total", 0)
    console.print(f"[bold green]{t('done', n=total, t=stamp)}[/bold green]")
    memory.close()


# -------------------------- report -------------------------- #


@app.command("report", help=t("report_help"))
def report_cmd(
    engagement: Path = typer.Option(Path("."), "--engagement", "-e"),
    title: str = typer.Option("Penetration Test Report", "--title"),
) -> None:
    engagement = engagement.resolve()
    cfg = load_config(engagement)
    auth = Authorization.load(engagement / "authorization.yaml")
    memory = Memory(engagement / cfg.paths.db_path)
    stamp = datetime.utcnow().strftime("%Y%m%d-%H%M%S")
    rp = engagement / cfg.paths.reports_dir / f"nighthawk-report-{stamp}.md"
    write_report(memory, auth, rp, title=title)
    console.print(f"[green]{t('report_written', path=rp)}[/green]")
    memory.close()


# -------------------------- tools -------------------------- #


@app.command("tools", help=t("tools_help"))
def tools_cmd() -> None:
    reg = default_registry()
    from rich.table import Table
    tbl = Table(title="Ferramentas Kali detectadas")
    tbl.add_column("nome")
    tbl.add_column("binário")
    tbl.add_column("fase")
    tbl.add_column("disponível")
    for info in reg.available_summary():
        tbl.add_row(
            info["name"],
            info["binary"],
            info["phase"],
            "[green]sim[/green]" if info["available"] else "[red]não[/red]",
        )
    console.print(tbl)


# -------------------------- status -------------------------- #


@app.command("status", help=t("status_help"))
def status_cmd(engagement: Path = typer.Option(Path("."), "--engagement", "-e")) -> None:
    cfg = load_config(engagement)
    try:
        auth = Authorization.load(engagement / "authorization.yaml")
    except Exception:
        console.print(f"[red]{t('auth_required')}[/red]")
        raise typer.Exit(code=2)
    db = engagement / cfg.paths.db_path
    if not db.exists():
        console.print("[yellow]Nenhum engajamento executado ainda.[/yellow]")
        return
    memory = Memory(db)
    s = memory.summary()
    console.print(f"[bold]Organização:[/bold] {auth.organization}")
    console.print(f"[bold]Hosts:[/bold] {s['hosts']}   [bold]Portas:[/bold] {s['ports']}   "
                  f"[bold]Web assets:[/bold] {s['web_assets']}")
    console.print(f"[bold]Total de achados:[/bold] {s['findings_total']}")
    for sev, n in (s.get('findings_by_severity') or {}).items():
        console.print(f"  - {sev}: {n}")
    memory.close()


# -------------------------- version -------------------------- #


@app.command("version", help=t("version_help"))
def version_cmd() -> None:
    console.print(f"NightHawk v{__version__}")


if __name__ == "__main__":
    app()
