# NightHawk — Início Rápido

> Você só precisa do escopo autorizado. O agente cuida do resto.

## 1. Instale (uma vez)

```bash
cd nighthawk
sudo bash install.sh
# Em seguida, instale o Ollama (gratuito) se ainda não tiver:
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.1:8b
```

## 2. Crie o engajamento

```bash
nighthawk init acme-2026
cd acme-2026
$EDITOR authorization.yaml
```

Preencha o escopo e marque `signed: true`:

```yaml
organization: "ACME Corporation"
contact: "seguranca@acme.example"
tester_name: "Seu Nome"
engagement_id: "ACME-2026-01"
starts_at: "2026-04-11T00:00:00+00:00"
ends_at:   "2026-04-25T23:59:59+00:00"
in_scope:
  - "*.acme.example"
  - "acme.example"
out_of_scope:
  - "payments.acme.example"
signed: true
```

## 3. Rode o agente autônomo

```bash
nighthawk run
```

É só isso. O NightHawk irá:

1. Validar a autorização e carregar o escopo.
2. Detectar automaticamente o backend de LLM (Ollama local por padrão).
3. Rodar reconhecimento passivo → enumeração → scanning → web scanning.
4. Popular a memória com hosts, portas, assets e achados.
5. Ao final, gerar um relatório profissional em **inglês** em
   `reports/nighthawk-report-YYYYMMDD-HHMMSS.md`.

Você pode acompanhar tudo na TUI em tempo real (em português), com
painéis de escopo, status da fase, últimos comandos e achados por
severidade.

## 4. Flags úteis

```bash
# Só planeja, não toca a rede
nighthawk run --dry-run

# Desliga a TUI (para CI, tmux headless)
nighthawk run --no-tui

# Aumenta a agressividade (1=stealth, 3=loud)
nighthawk run -a 3

# Limita o número total de passos
nighthawk run --max-steps 40

# Aceita ações "soft-blocked" sem perguntar (use com consciência)
nighthawk run --yolo
```

## 5. Outros comandos

```bash
nighthawk tools          # lista ferramentas Kali detectadas
nighthawk status         # resumo do engajamento atual
nighthawk report         # regera o relatório a partir da memória
nighthawk version
```

## 6. Usando um LLM gratuito remoto em vez do Ollama

Se você preferir usar uma API compatível com OpenAI (Groq, OpenRouter
com modelo gratuito, LM Studio local, vLLM, etc.), basta exportar:

```bash
export OPENAI_API_BASE="https://api.groq.com/openai/v1"
export OPENAI_API_KEY="sua-chave-gratuita"
export NIGHTHAWK_MODEL="llama-3.1-70b-versatile"
```

Nada é hard-coded. Nenhum dado é enviado para fora do escopo do LLM
escolhido.
