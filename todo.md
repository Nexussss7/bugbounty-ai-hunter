# BugBounty AI Hunter - TODO

## Database Schema
- [x] Tabela de programas de bug bounty (targets)
- [x] Tabela de sessões de caça (hunting sessions)
- [x] Tabela de mensagens do chat (commands e outputs)
- [x] Tabela de vulnerabilidades encontradas
- [x] Tabela de relatórios gerados

## Backend - Integração IA
- [x] Configurar integração com LLM
- [x] Criar procedure para iniciar sessão de caça
- [x] Criar procedure para enviar output e receber próximo comando
- [x] Implementar lógica de análise de vulnerabilidades
- [x] Sistema de confirmação de falhas
- [x] Base de conhecimento de vetores de ataque (SQL injection, XSS, CSRF, RCE, SSRF, XXE, etc.)

## Frontend - Chat Interativo
- [x] Interface de chat em tempo real
- [x] Input para descrição do programa e escopo
- [x] Exibição de comandos gerados pela IA
- [x] Input para colar outputs do Kali Linux
- [x] Histórico de comandos e respostas
- [x] Indicadores de progresso da caça

## Gerenciamento de Programas
- [x] CRUD de programas de bug bounty
- [x] Gerenciamento de escopos (in-scope/out-of-scope)
- [x] Lista de sessões de caça por programa
- [x] Dashboard com estatísticas

## Sistema de Relatórios
- [x] Geração automática de relatórios de vulnerabilidades
- [x] Detalhes técnicos, POC e severidade
- [x] Recomendações de correção
- [ ] Exportação em PDF
- [ ] Exportação em JSON
- [x] Exportação em Markdown

## Tracking e Histórico
- [x] Checklist de vetores de ataque testados
- [x] Histórico persistente de sessões
- [ ] Sistema de tags e categorização
- [ ] Busca e filtros de sessões antigas

## Testes
- [x] Testes de integração com LLM
- [x] Testes de geração de comandos
- [x] Testes de análise de outputs
- [ ] Testes de geração de relatórios

## Mudança Solicitada - Chat Conversacional
- [x] Refatorar interface para chat contínuo estilo ChatGPT
- [x] Remover botões separados de "Gerar Comando" e "Enviar Output"
- [x] Implementar input único de chat onde usuário conversa naturalmente
- [x] IA responde com comandos, análises e próximos passos no fluxo da conversa
- [x] Manter histórico visual de toda a conversa
- [x] Permitir copiar comandos sugeridos pela IA
- [x] Fluxo natural: usuário descreve alvo → IA sugere comando → usuário cola output → IA analisa → continua conversa
