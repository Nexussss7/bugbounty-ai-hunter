# NightHawk — Modelo de Segurança

NightHawk é uma ferramenta de ataque. Sua segurança operacional é
equivalente à de um pentester humano experiente rodando uma sessão — com
camadas automáticas para impedir acidentes, erros ou desvios de escopo.

## Camada 1 — Autorização assinada

NightHawk se **recusa a executar** sem um `authorization.yaml` válido
contendo:

- nome e contato do responsável legal,
- identificador único do engajamento,
- janela temporal (`starts_at` / `ends_at`),
- listas `in_scope` e `out_of_scope`,
- flag `signed: true`.

Se qualquer campo estiver ausente, a janela estiver fora do período, ou
`signed != true`, o agente encerra imediatamente. Isto é equivalente a
um "kill switch" legal.

## Camada 2 — Guarda de escopo (fail-closed)

Antes de executar **cada** comando, o `ScopeGuard`:

1. Extrai todos os hosts/URLs/CIDRs do comando.
2. Compara com `in_scope` e `out_of_scope` (out_of_scope vence).
3. Se um alvo extraído estiver fora do escopo → **bloqueia**.
4. Se nenhum alvo for extraído mas o comando parecer tocar a rede →
   **bloqueia** também (fail-closed).

O usuário não tem como "enganar" o LLM a rodar contra um alvo externo,
porque o guarda é aplicado depois do LLM, sobre o comando final.

## Camada 3 — Portão de ações destrutivas

O `SafetyGate` aplica duas blocklists:

- **Hard blocklist**: bloqueio imediato, sem pergunta. Ex.: `rm -rf /`,
  `mkfs`, `dd if=/dev/zero`, `shutdown`, `reboot`, `iptables -F`.
- **Soft blocklist**: precisa de confirmação humana, a menos que
  `--yolo` seja passado. Ex.: `hydra`, `msfconsole`, `metasploit`,
  `exploit`, `wget -O`, etc.

Além disso, há um limite global de tentativas de senha
(`max_password_attempts`) que corta comandos como
`hydra -t 999 ssh://...`.

## Camada 4 — Rate-limiting por host

O executor mantém o timestamp da última requisição por host e garante
no mínimo `1 / per_host_rate_limit` segundos entre requisições, melhor
esforço, para não derrubar o alvo.

## Camada 5 — Timeout por comando

Cada subprocess tem `command_timeout_sec` (padrão 900s). O processo é
morto na expiração e o agente registra `timed_out=True`.

## Camada 6 — Journaling auditável

Todo comando executado vira:

- uma linha JSON em `.nighthawk/journal.jsonl` (timestamp, rc, duração,
  bloqueios),
- um arquivo de evidência em `evidence/NNNN.txt` (stdout + stderr).

Isso permite **reproduzir** o engajamento passo-a-passo, provar o que
foi feito, e justificar cada ação em auditorias.

## Camada 7 — Dry-run

`nighthawk run --dry-run` executa todo o loop **sem tocar a rede**. É
útil para revisar o plano antes de apertar o gatilho.

## O que NightHawk NÃO faz

NightHawk **não** automatiza:

- Ataques de negação de serviço em massa,
- Comprometimento de supply-chain,
- Evasão de detecção para fins maliciosos,
- Exploração de alvos não autorizados,
- Qualquer coisa fora do escopo assinado.

Se você quiser que o agente faça exploração ativa (SQLi POC, upload de
webshell em lab, etc.), use um engajamento explicitamente autorizado
para isso, ative a fase `exploit` e passe `--yolo`. O agente ainda
respeitará o escopo e as hard blocklists.

## Responsabilidade legal

Usar o NightHawk contra sistemas sem autorização por escrito é
**ilegal** em praticamente todas as jurisdições e é proibido pela
licença do projeto. A responsabilidade é sempre de quem aperta o botão.
