# NightHawk — Autonomous Pentest Agent for Kali Linux

**100% free, 100% local, 100% autonomous.**

NightHawk is a fully autonomous penetration-testing agent designed to run
natively on Kali Linux. It uses a local LLM (via [Ollama](https://ollama.com)
by default — no API keys, no cloud, no cost) to plan, execute, observe and
chain the output of real Kali tools (nmap, nuclei, ffuf, httpx, gobuster,
sqlmap, nikto, wpscan, dalfox, amass, subfinder, whatweb, and many more)
until an authorized scope has been thoroughly assessed. It then writes a
professional Markdown report with CVSS scoring, reproductions, and
remediation advice.

Unlike copy-paste "AI command generators", NightHawk closes the loop:

```
   ┌────────────┐   plan    ┌────────────┐   execute   ┌────────────┐
   │  Planner   │──────────▶│  Executor  │────────────▶│  Kali CLI  │
   │  (LLM)     │           │  (sandbox) │             │  tools     │
   └─────▲──────┘           └─────┬──────┘             └─────┬──────┘
         │                         │                         │
         │   observe / reflect     ▼                         ▼
         │                  ┌────────────┐          ┌────────────┐
         └──────────────────│   Memory   │◀─────────│   Parser   │
                            │  (SQLite)  │          │  (struct.) │
                            └────────────┘          └────────────┘
```

## Why NightHawk?

| Feature                         | NightHawk | PentestGPT | HackingBuddyGPT | Copy-paste scripts |
| ------------------------------- | :-------: | :--------: | :-------------: | :----------------: |
| Runs fully offline (free LLM)   |    YES    |     no     |       no        |         —          |
| Really executes commands        |    YES    |     no     |      yes        |        yes         |
| Scope enforcement (hard guard)  |    YES    |     no     |       no        |         no         |
| Structured parsers for outputs  |    YES    |     no     |       no        |         no         |
| Persistent memory across runs   |    YES    |     no     |       no        |         no         |
| CVSS + Markdown pro report      |    YES    |     no     |       no        |         no         |
| Destructive-action gate         |    YES    |     no     |       no        |         no         |
| TUI w/ live findings            |    YES    |     no     |       no        |         no         |

## Legal & Ethical Use

NightHawk refuses to run until you have created and signed an
`authorization.yaml` file in the engagement directory that names:

- the legal entity authorizing the test,
- the in-scope assets (domains, IPs, CIDRs, URLs),
- the out-of-scope assets,
- the engagement start/end timestamps,
- your name and contact.

Running NightHawk against systems you do not have **written permission** to
test is illegal in most jurisdictions and is explicitly disallowed by the
NightHawk license. NightHawk is built for authorized engagements, bug
bounty programs with a defined scope, CTFs, lab environments, and your
own infrastructure.

## Installation (Kali Linux)

```bash
# 1. Clone and enter the tool
cd nighthawk
sudo bash install.sh

# 2. Pull a local model (free, runs on CPU or GPU)
ollama pull llama3.1:8b        # good default
# or:
ollama pull qwen2.5-coder:7b   # best for tool-use
ollama pull mistral-nemo:12b   # stronger reasoning

# 3. Create an engagement directory and authorization file
nighthawk init my-engagement
cd my-engagement
$EDITOR authorization.yaml     # fill scope + sign it

# 4. Run the autonomous agent
nighthawk run --goal "Find web vulnerabilities on the in-scope assets"
```

## Free LLM backends supported

NightHawk is LLM-agnostic. It will try backends in this order, falling back
automatically if a backend is unavailable, so you are **never forced to pay**:

1. **Ollama** (default) — fully local, no account, no keys. Works on CPU.
2. **llama.cpp server** — drop in any GGUF you like.
3. **OpenAI-compatible endpoints** — use any free-tier host you trust
   (Groq, OpenRouter free models, Together free, LM Studio, vLLM, etc.)
   by setting `OPENAI_API_BASE` and `OPENAI_API_KEY`.
4. **Anthropic / OpenAI paid** — optional, only if you *want* to pay.

No backend is hard-coded and no telemetry is sent anywhere.

## Features at a glance

- **Autonomous think-act-observe loop** with reflection and re-planning
- **Scope hard-guard** — every command is parsed for targets, and any
  target outside the signed scope aborts execution
- **Destructive-action gate** — commands flagged as destructive (DoS,
  password-spray beyond N attempts, file uploads, persistent shells,
  `rm`/`dd`/`mkfs`, etc.) require explicit human approval in the TUI
- **Rate limiting** per host to avoid hammering targets
- **Dry-run mode** — see the plan without touching the network
- **Structured parsers** for nmap XML, nuclei JSON, httpx JSON, ffuf
  JSON, gobuster, whatweb, wpscan, sqlmap, nikto, and more
- **SQLite memory** — hosts, services, web paths, findings, evidence,
  all deduplicated and queryable between runs
- **Rich TUI** with live log, findings panel, scope panel, and cost=0 badge
- **Professional Markdown report** with Executive Summary, Methodology,
  Findings (CVSS v3.1), Evidence, Timeline, Remediation
- **Plugin tools** — drop a Python file in `nighthawk/tools/` implementing
  `Tool` and it is auto-registered
- **Offline knowledge base** of 50+ vulnerability classes and checks
- **Replay logs** — every command + output is journaled (JSONL) so you
  can reproduce the engagement exactly

## Quick example

```bash
$ nighthawk run --goal "Enumerate web and find auth bypasses" \
                --max-steps 80 \
                --phase recon,scan,web \
                --aggressiveness 3

  NightHawk 1.0.0    cost: $0.00    backend: ollama/llama3.1:8b
  ─────────────────────────────────────────────────────────────
  [phase recon]  step 1/80
  ▸ plan  : passive subdomain enumeration via subfinder
  ▸ cmd   : subfinder -d example.com -silent -all
  ▸ out   : 42 subdomains discovered (stored)
  [phase recon]  step 2/80
  ▸ plan  : probe subdomains for live web
  ▸ cmd   : httpx -l hosts.txt -tech-detect -status-code -json
  ...
  [phase web]    step 37/80
  ▸ finding: reflected XSS at https://app.example.com/search?q=
  ▸ severity: High (CVSS 7.4)
  ▸ evidence: dalfox JSON saved to evidence/037-dalfox.json
```

See `docs/ARCHITECTURE.md` for the internals and `docs/WRITING_TOOLS.md` to
add your own tool modules.
