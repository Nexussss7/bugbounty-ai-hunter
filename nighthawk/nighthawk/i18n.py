"""Mensagens em português para a interface do NightHawk.

Regra de ouro do projeto:
    * TUDO que o usuário vê é em PORTUGUÊS.
    * O relatório final gerado é em INGLÊS (exigência do cliente).
"""

PT = {
    "banner": "NightHawk — Agente Autônomo de Pentest para Kali Linux",
    "cost_free": "custo: US$ 0,00 (modelo local)",
    "starting": "Iniciando agente...",
    "loading_config": "Carregando configuração...",
    "loading_scope": "Carregando escopo autorizado...",
    "auth_required": (
        "Arquivo authorization.yaml ausente ou não assinado. "
        "Crie-o com 'nighthawk init' antes de executar."
    ),
    "auth_expired": "Autorização expirada (verifique datas de início/fim).",
    "auth_ok": "Autorização validada para {org}.",
    "scope_in": "Alvos dentro do escopo: {n}",
    "scope_out": "Alvos fora do escopo: {n}",
    "llm_probe": "Testando backends de LLM disponíveis...",
    "llm_ok": "LLM pronto: {backend} / {model}",
    "llm_none": (
        "Nenhum backend de LLM disponível. Instale o Ollama (gratuito) com:\n"
        "  curl -fsSL https://ollama.com/install.sh | sh\n"
        "  ollama pull llama3.1:8b"
    ),
    "phase_start": "[fase {phase}] iniciando",
    "phase_end": "[fase {phase}] concluída ({n} achados)",
    "step": "passo {i}/{n}",
    "plan": "plano",
    "cmd": "comando",
    "out": "saída",
    "finding": "achado",
    "severity": "severidade",
    "evidence": "evidência",
    "blocked_scope": "Comando bloqueado pelo guarda de escopo: alvo '{tgt}' fora do escopo.",
    "blocked_hard": "Comando bloqueado pela blocklist dura: '{tok}'.",
    "blocked_soft": "Comando perigoso '{tok}' — exige confirmação humana (ou --yolo).",
    "destructive_confirm": "Confirmar execução de comando destrutivo? [s/N] ",
    "journal_wrote": "Evento registrado no journal: {n}",
    "report_generating": "Gerando relatório final em inglês...",
    "report_written": "Relatório salvo em: {path}",
    "done": "Engajamento concluído. Achados: {n}. Tempo: {t}.",
    "goodbye": "Até logo, hunter.",
    "dry_run": "(modo dry-run — nada será executado)",
    "not_kali_warn": "Aviso: não detectei Kali Linux. Algumas ferramentas podem estar ausentes.",
    "tool_missing": "Ferramenta ausente no sistema: {tool}. Pulando este passo.",
    "rate_limit_wait": "Rate limit: aguardando {s:.1f}s para {host}",
    "reflection": "reflexão do agente",
    "replanning": "replanejando com base em novos indícios...",
    "err_llm": "Erro no LLM: {err}",
    "err_exec": "Erro ao executar comando: {err}",
    "timeout": "Comando atingiu timeout ({s}s) e foi encerrado.",
    "init_ok": "Engajamento '{name}' criado em {path}. Edite authorization.yaml.",
    "init_exists": "O diretório '{path}' já existe.",
    "run_help": "Executa o agente autônomo com base no escopo autorizado.",
    "init_help": "Cria um novo diretório de engajamento com templates.",
    "status_help": "Mostra o status do último engajamento (achados, fase, etc.).",
    "report_help": "Regera o relatório em inglês a partir da memória atual.",
    "tools_help": "Lista ferramentas Kali detectadas e suas versões.",
    "version_help": "Mostra a versão do NightHawk.",
}


def t(key: str, **kwargs) -> str:
    msg = PT.get(key, key)
    if kwargs:
        try:
            return msg.format(**kwargs)
        except Exception:
            return msg
    return msg
