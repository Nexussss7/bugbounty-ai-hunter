"""Registro declarativo das ferramentas Kali que o agente pode usar.

Cada Tool declara:
  - nome canônico
  - fase padrão (recon/enum/scan/web/exploit)
  - template(s) de comando (Jinja2) com slots para alvo(s)
  - nível de agressividade exigido
  - se é destrutivo (passa pelo soft blocklist)

O LLM recebe um resumo compacto deste registro para escolher ferramentas
reais em vez de inventar flags. O agente também pode rodar ferramentas
diretamente no modo "mão-leve" sem LLM, para fases determinísticas.
"""
from __future__ import annotations

import shutil
from dataclasses import dataclass, field


@dataclass
class Tool:
    name: str
    binary: str
    phase: str
    description: str
    templates: list[str]
    min_aggressiveness: int = 1
    destructive: bool = False
    tags: tuple[str, ...] = ()

    @property
    def available(self) -> bool:
        return shutil.which(self.binary) is not None


@dataclass
class ToolRegistry:
    tools: dict[str, Tool] = field(default_factory=dict)

    def add(self, tool: Tool) -> None:
        self.tools[tool.name] = tool

    def by_phase(self, phase: str, aggressiveness: int = 2) -> list[Tool]:
        return [
            t for t in self.tools.values()
            if t.phase == phase and t.min_aggressiveness <= aggressiveness and t.available
        ]

    def available_summary(self) -> list[dict]:
        out = []
        for t in self.tools.values():
            out.append({
                "name": t.name,
                "binary": t.binary,
                "phase": t.phase,
                "available": t.available,
                "description": t.description,
            })
        return out

    def render_prompt_catalog(self, aggressiveness: int = 2) -> str:
        lines = []
        for t in self.tools.values():
            if not t.available or t.min_aggressiveness > aggressiveness:
                continue
            lines.append(
                f"- {t.name} (phase={t.phase}, bin={t.binary}): {t.description}"
            )
        return "\n".join(lines)


def default_registry() -> ToolRegistry:
    r = ToolRegistry()

    # ---------------- recon (passive & DNS) ---------------- #
    r.add(Tool(
        name="subfinder", binary="subfinder", phase="recon",
        description="Passive subdomain enumeration.",
        templates=["subfinder -d {domain} -silent -all"],
        tags=("dns", "passive"),
    ))
    r.add(Tool(
        name="amass_passive", binary="amass", phase="recon",
        description="Passive asset discovery via amass.",
        templates=["amass enum -passive -d {domain}"],
        tags=("dns", "passive"),
    ))
    r.add(Tool(
        name="assetfinder", binary="assetfinder", phase="recon",
        description="Subdomain discovery.",
        templates=["assetfinder --subs-only {domain}"],
        tags=("dns", "passive"),
    ))
    r.add(Tool(
        name="waybackurls", binary="waybackurls", phase="recon",
        description="URL discovery via Wayback Machine.",
        templates=["waybackurls {domain}"],
        tags=("urls", "passive"),
    ))
    r.add(Tool(
        name="gau", binary="gau", phase="recon",
        description="URL collection from multiple sources.",
        templates=["gau --subs {domain}"],
        tags=("urls", "passive"),
    ))
    r.add(Tool(
        name="dig", binary="dig", phase="recon",
        description="DNS lookup.",
        templates=[
            "dig +short {domain}",
            "dig +short TXT {domain}",
            "dig +short MX {domain}",
            "dig +short NS {domain}",
        ],
        tags=("dns",),
    ))
    r.add(Tool(
        name="whois", binary="whois", phase="recon",
        description="WHOIS lookup.",
        templates=["whois {domain}"],
        tags=("dns",),
    ))

    # ---------------- enum (live hosts + ports) ---------------- #
    r.add(Tool(
        name="httpx", binary="httpx", phase="enum",
        description="Live HTTP probing with tech, title, status.",
        templates=[
            "httpx -l {listfile} -silent -json -tech-detect -title -status-code -follow-redirects -timeout 10",
        ],
        tags=("http",),
    ))
    r.add(Tool(
        name="naabu", binary="naabu", phase="enum",
        description="Fast TCP SYN port scanner.",
        templates=["naabu -host {host} -silent -top-ports 1000"],
        min_aggressiveness=2,
        tags=("ports",),
    ))
    r.add(Tool(
        name="nmap", binary="nmap", phase="scan",
        description="Port/service/version scanning.",
        templates=[
            "nmap -sV -sC -Pn -T3 -p- --max-retries 2 -oX - {host}",
            "nmap -sV -sC -Pn -T3 --top-ports 1000 -oX - {host}",
        ],
        min_aggressiveness=2,
        tags=("ports", "services"),
    ))
    r.add(Tool(
        name="masscan", binary="masscan", phase="scan",
        description="Very fast TCP port scanner.",
        templates=["masscan -p1-65535 --rate 500 -oG - {host}"],
        min_aggressiveness=3,
        tags=("ports",),
    ))
    r.add(Tool(
        name="whatweb", binary="whatweb", phase="enum",
        description="Technology fingerprinting.",
        templates=["whatweb --color=never -a 3 {url}"],
        tags=("http",),
    ))
    r.add(Tool(
        name="wafw00f", binary="wafw00f", phase="enum",
        description="Detects WAF in front of the target.",
        templates=["wafw00f {url}"],
        tags=("http",),
    ))

    # ---------------- web vuln scanning ---------------- #
    r.add(Tool(
        name="nuclei", binary="nuclei", phase="web",
        description="Template-based vulnerability scanner.",
        templates=[
            "nuclei -silent -jsonl -severity low,medium,high,critical -u {url}",
            "nuclei -silent -jsonl -severity low,medium,high,critical -l {listfile}",
        ],
        tags=("vuln",),
    ))
    r.add(Tool(
        name="nikto", binary="nikto", phase="web",
        description="Legacy but useful web server scanner.",
        templates=["nikto -ask no -Tuning 1,2,3,4,5,7 -h {url}"],
        min_aggressiveness=2,
        tags=("vuln",),
    ))
    r.add(Tool(
        name="ffuf", binary="ffuf", phase="web",
        description="Content discovery / fuzzing.",
        templates=[
            "ffuf -u {url}/FUZZ -w /usr/share/seclists/Discovery/Web-Content/common.txt -mc 200,204,301,302,307,401,403 -o /tmp/ffuf.json -of json -s",
        ],
        min_aggressiveness=2,
        tags=("content",),
    ))
    r.add(Tool(
        name="gobuster_dir", binary="gobuster", phase="web",
        description="Directory brute-forcing.",
        templates=[
            "gobuster dir -u {url} -w /usr/share/seclists/Discovery/Web-Content/common.txt -q -t 20",
        ],
        min_aggressiveness=2,
        tags=("content",),
    ))
    r.add(Tool(
        name="feroxbuster", binary="feroxbuster", phase="web",
        description="Recursive content discovery.",
        templates=[
            "feroxbuster -u {url} -w /usr/share/seclists/Discovery/Web-Content/common.txt -q -t 20 --silent",
        ],
        min_aggressiveness=2,
        tags=("content",),
    ))
    r.add(Tool(
        name="katana", binary="katana", phase="web",
        description="Headless crawler for modern apps.",
        templates=["katana -u {url} -silent -jc -kf all"],
        tags=("crawl",),
    ))
    r.add(Tool(
        name="wpscan", binary="wpscan", phase="web",
        description="WordPress scanner.",
        templates=["wpscan --no-update --disable-tls-checks --random-user-agent --url {url}"],
        tags=("cms",),
    ))
    r.add(Tool(
        name="dalfox", binary="dalfox", phase="web",
        description="Parameter-based XSS scanner.",
        templates=["dalfox url {url} --silence --skip-bav --format json"],
        min_aggressiveness=2,
        tags=("xss",),
    ))
    r.add(Tool(
        name="sqlmap", binary="sqlmap", phase="web",
        description="Automatic SQL injection detection.",
        templates=[
            "sqlmap -u {url} --batch --level=2 --risk=1 --random-agent --output-dir=/tmp/sqlmap",
        ],
        min_aggressiveness=3,
        destructive=False,
        tags=("sqli",),
    ))

    # ---------------- exploit (gated) ---------------- #
    r.add(Tool(
        name="searchsploit", binary="searchsploit", phase="exploit",
        description="Offline exploit-db search.",
        templates=["searchsploit {term}"],
        tags=("exploit",),
    ))

    return r
