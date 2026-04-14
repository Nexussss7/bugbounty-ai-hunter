# NightHawk — Arquitetura

> Nota: a interface do NightHawk é em **português**. Só o relatório final é
> em **inglês**, por exigência de clientes multinacionais. Esta documentação
> técnica também está em português.

## Visão Geral

NightHawk é um agente autônomo de pentest. O usuário fornece apenas um
**arquivo de autorização assinado** descrevendo o escopo e o agente cuida
do ciclo completo: reconhecimento, enumeração, varredura, varredura de
vulnerabilidades, verificação e relatório.

```
┌───────────────────────────────────────────────────────────────────────────┐
│                            NightHawk Agent                                 │
│                                                                            │
│    plan ──▶ execute ──▶ parse ──▶ memorize ──▶ reflect ──▶ (next phase)    │
│     ▲          │          │          │            │                        │
│     │          ▼          ▼          ▼            │                        │
│     │     ┌────────┐  ┌──────┐  ┌──────┐          │                        │
│     └─────│  LLM   │  │ Kali │  │SQLite│──────────┘                        │
│           │ local  │  │ bins │  │memory│                                   │
│           └────────┘  └──────┘  └──────┘                                   │
│                                                                            │
│                  ┌────────────── guards ──────────────┐                    │
│                  │  scope · safety · rate-limit · dry │                    │
│                  └────────────────────────────────────┘                    │
└───────────────────────────────────────────────────────────────────────────┘
```

## Componentes

| Módulo | Papel |
|---|---|
| `cli.py` | Entrada em português (Typer). Subcomandos `init`, `run`, `report`, `tools`, `status`, `version`. |
| `config.py` | Carregamento hierárquico da configuração (default → env → local). |
| `scope.py` | Modelo de autorização e **guarda de escopo** (fail-closed). |
| `safety.py` | **Portão de ações destrutivas** (hard/soft blocklist, limite de tentativas de senha). |
| `executor.py` | Execução segura em subprocess, timeout, rate-limit por host, journaling JSONL, evidência por passo. |
| `tools/registry.py` | Registro declarativo de ferramentas Kali com templates Jinja-lite por fase. |
| `parsers/*.py` | Parsers estruturados para nmap, nuclei, httpx, ffuf, subfinder, etc. |
| `memory.py` | Banco SQLite com hosts, portas, web_assets, web_paths, findings, events. Deduplicação por hash. |
| `knowledge/vulns.py` | Base offline de classes de vulnerabilidade para normalização, CVSS e remediação. |
| `llm/` | Backends intercambiáveis: Ollama (local, gratuito) → OpenAI-compatível. |
| `prompts.py` | Prompts em inglês para o LLM (melhor raciocínio) + extrator tolerante de JSON. |
| `agent.py` | **Loop autônomo**: plan → execute → analyze → memorize → reflect. Fallback determinístico quando o LLM falha. |
| `reporting.py` | Gerador de relatório Markdown **em inglês** com CVSS v3.1, apêndice de assets e timeline. |
| `tui.py` | Interface Rich em português com painéis de escopo, status, últimos comandos e achados. |
| `i18n.py` | Mensagens em português para toda a interface. |

## Fluxo de um passo

1. **plan** — o agente consulta o LLM pedindo o próximo comando em JSON.
   Se o LLM falhar ou responder algo inválido, o agente cai para um
   plano determinístico com base no `ToolRegistry` e na memória atual.
2. **guard check** — o `ScopeGuard` extrai alvos do comando e bloqueia
   tudo que não estiver no in-scope. Fail-closed: comandos de rede sem
   alvo identificável são recusados.
3. **safety check** — o `SafetyGate` compara o comando com blocklists.
   Hard blocks são absolutos. Soft blocks exigem `--yolo` ou confirmação.
4. **execute** — subprocess assíncrono com timeout e rate-limit por host.
   Evidência é gravada em `evidence/NNNN.txt` e um evento JSONL vai para
   `.nighthawk/journal.jsonl`.
5. **parse** — parsers estruturados extraem hosts, portas, URLs e
   achados brutos. Nada é inventado: só o que a ferramenta efetivamente
   reportou.
6. **memorize** — o SQLite é atualizado. Findings passam por deduplicação
   (hash de título + asset + severidade).
7. **analyze (LLM)** — opcionalmente o LLM é chamado para extrair
   achados semânticos adicionais do texto, validados contra a memória.
8. **reflect** — a cada N passos, o LLM é consultado para possivelmente
   mudar de fase.

## Fases suportadas

`recon → enum → scan → web → exploit → report`

Cada fase tem um conjunto de ferramentas Kali no `ToolRegistry`. Você
pode desativar ou adicionar fases em `nighthawk.yaml`:

```yaml
agent:
  phases: [recon, enum, scan, web, report]
  aggressiveness: 2
```

## Autonomia total

O usuário só precisa:

1. Rodar `nighthawk init meu-engajamento`
2. Preencher `authorization.yaml` (escopo + assinatura)
3. Rodar `nighthawk run`

O agente faz **todo o resto** sozinho e produz o relatório em inglês
em `reports/nighthawk-report-YYYYMMDD-HHMMSS.md`.

## Por que custo zero?

- **Padrão: Ollama local** — `llama3.1:8b`, `qwen2.5-coder:7b`,
  `mistral-nemo:12b`. Roda em CPU ou GPU, sem chave, sem conta.
- **Fallback: OpenAI-compatível** — aponte para qualquer endpoint
  gratuito compatível (Groq/OpenRouter/etc.) via variáveis de ambiente.
- **Nenhum backend é hard-coded.** Nenhuma telemetria é enviada.

## Extensibilidade

- Adicione uma ferramenta em `nighthawk/tools/registry.py` ou crie seu
  próprio registro.
- Adicione um parser em `nighthawk/parsers/` e use-o em `agent.analyze`.
- Adicione classes de vulnerabilidade em `nighthawk/knowledge/vulns.py`.
- Sobrescreva qualquer chave de configuração em `nighthawk.yaml` no
  diretório do engajamento.
