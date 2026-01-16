# 🎯 BugBounty AI Hunter

**Plataforma de IA visionária para caça profunda de vulnerabilidades via Kali Linux**

Uma ferramenta revolucionária que combina inteligência artificial avançada com técnicas profissionais de bug bounty hunting para automatizar e potencializar a descoberta de vulnerabilidades de segurança.

![License](https://img.shields.io/badge/license-MIT-green)
![TypeScript](https://img.shields.io/badge/TypeScript-5.9-blue)
![React](https://img.shields.io/badge/React-19-61DAFB)
![Node.js](https://img.shields.io/badge/Node.js-22-339933)

## 🚀 Funcionalidades Principais

### 🤖 IA Especializada em Segurança Ofensiva
- **Geração inteligente de comandos Kali Linux** passo a passo
- **Análise automática de outputs** com detecção de padrões de vulnerabilidades
- **Base de conhecimento completa** de 15+ tipos de vulnerabilidades
- **Progressão adaptativa** baseada em resultados anteriores
- **Zero restrições** - IA técnica focada em resultados

### 🔍 Caça Profunda e Sistemática
- **Reconhecimento** → **Enumeração** → **Exploração** → **Confirmação**
- Testes de todas as vulnerabilidades conhecidas:
  - SQL Injection (SQLi)
  - Cross-Site Scripting (XSS)
  - Cross-Site Request Forgery (CSRF)
  - Remote Code Execution (RCE)
  - Server-Side Request Forgery (SSRF)
  - XML External Entity (XXE)
  - Local/Remote File Inclusion (LFI/RFI)
  - Authentication Bypass
  - IDOR (Insecure Direct Object Reference)
  - Security Misconfiguration
  - Sensitive Data Exposure
  - Broken Access Control
  - API Security Issues
  - Business Logic Flaws

### 💬 Chat Interativo em Tempo Real
- Interface de chat profissional para interação com a IA
- Histórico completo de comandos executados e outputs
- Visualização clara de comandos gerados vs outputs do Kali
- Sidebar com vulnerabilidades detectadas em tempo real
- Indicadores visuais de severidade (Critical, High, Medium, Low)

### 📊 Gerenciamento Completo
- **Programas de Bug Bounty**: CRUD completo com gestão de escopos
- **Sessões de Caça**: Criação, pausa, retomada e histórico
- **Tracking de Vetores**: Checklist de ataques já testados
- **Dashboard**: Visão geral com estatísticas e métricas

### 📝 Relatórios Profissionais
- Geração automática de relatórios de bug bounty
- Formato Markdown com estrutura profissional
- Inclui: Executive Summary, Metodologia, Findings, POC, Remediação
- Exportação para download
- Classificação CVSS de severidade

## 🎨 Design Cybersecurity

Interface com tema **dark hacker** profissional:
- Fundo escuro (blue-black)
- Texto verde brilhante (hacker theme)
- Fonte monospace (JetBrains Mono, Fira Code)
- Scrollbar customizado
- Animações sutis
- Visual terminal-like

## 🛠️ Stack Tecnológica

### Backend
- **Node.js 22** + **TypeScript 5.9**
- **tRPC 11** - Type-safe API
- **Express 4** - Web server
- **Drizzle ORM** - Database ORM
- **MySQL/TiDB** - Database
- **Manus LLM** - AI integration

### Frontend
- **React 19** - UI framework
- **TypeScript** - Type safety
- **TailwindCSS 4** - Styling
- **Wouter** - Routing
- **shadcn/ui** - Component library
- **Lucide React** - Icons
- **Streamdown** - Markdown rendering

### DevOps
- **Vitest** - Testing framework
- **pnpm** - Package manager
- **GitHub** - Version control
- **Vercel** - Deployment (recommended)

## 📦 Instalação

### Pré-requisitos
- Node.js 22+
- pnpm 10+
- MySQL/TiDB database
- Kali Linux (para executar comandos)

### Setup Local

```bash
# Clone o repositório
git clone https://github.com/seu-usuario/bugbounty-ai-hunter.git
cd bugbounty-ai-hunter

# Instale dependências
pnpm install

# Configure variáveis de ambiente
cp .env.example .env
# Edite .env com suas credenciais

# Execute migrações do banco
pnpm db:push

# Inicie o servidor de desenvolvimento
pnpm dev
```

Acesse `http://localhost:3000`

## 🎯 Como Usar

### 1. Criar Programa de Bug Bounty

1. Acesse "Programas" no menu
2. Clique em "Novo Programa"
3. Defina nome, descrição e escopo:
   - **In-Scope**: Alvos autorizados (ex: `*.example.com`)
   - **Out-of-Scope**: Alvos proibidos (ex: `admin.example.com`)
4. Salve o programa

### 2. Iniciar Sessão de Caça

1. No programa criado, clique em "Iniciar Sessão de Caça"
2. A IA irá gerar o primeiro comando de reconhecimento
3. Copie o comando e execute no seu Kali Linux

### 3. Workflow de Caça

```
┌─────────────────────────────────────┐
│  1. IA gera comando Kali Linux      │
│     (ex: nmap -sV target.com)       │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  2. Você executa no Kali Linux      │
│     e copia o output completo       │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  3. Cola output na interface        │
│     e clica "Enviar Output"         │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│  4. IA analisa resultado e:         │
│     - Detecta vulnerabilidades      │
│     - Gera próximo comando          │
│     - Sugere próximos passos        │
└──────────────┬──────────────────────┘
               │
               ▼
         Repete ciclo
```

### 4. Gerar Relatório

1. Após encontrar vulnerabilidades, vá em "Relatórios"
2. Clique em "Gerar Relatório"
3. Selecione a sessão
4. A IA cria relatório profissional automaticamente
5. Baixe em Markdown

## 🧪 Testes

```bash
# Executar todos os testes
pnpm test

# Executar testes específicos
pnpm test server/ai-hunter.test.ts

# Executar com coverage
pnpm test --coverage
```

## 🔒 Segurança e Ética

⚠️ **IMPORTANTE**: Esta ferramenta é para uso **AUTORIZADO** apenas.

- Use apenas em programas de bug bounty oficiais
- Respeite os escopos definidos (in-scope/out-of-scope)
- Nunca teste sistemas sem permissão explícita
- Siga as regras de cada programa de bug bounty
- Reporte vulnerabilidades de forma responsável

**O uso indevido desta ferramenta é ilegal e antiético.**

## 📚 Documentação

### Estrutura do Projeto

```
bugbounty-ai-hunter/
├── client/               # Frontend React
│   ├── src/
│   │   ├── pages/       # Páginas da aplicação
│   │   ├── components/  # Componentes reutilizáveis
│   │   └── lib/         # Utilitários e configs
├── server/              # Backend Node.js
│   ├── routers.ts       # tRPC routers
│   ├── db.ts            # Database helpers
│   ├── ai-hunter.ts     # Lógica de IA
│   └── _core/           # Core framework
├── drizzle/             # Database schema
└── shared/              # Código compartilhado
```

### API Endpoints (tRPC)

- `programs.*` - Gerenciamento de programas
- `sessions.*` - Gerenciamento de sessões
- `hunting.*` - Comandos e análise de IA
- `vulnerabilities.*` - Vulnerabilidades encontradas
- `reports.*` - Geração de relatórios

## 🤝 Contribuindo

Contribuições são bem-vindas! Por favor:

1. Fork o projeto
2. Crie uma branch para sua feature (`git checkout -b feature/AmazingFeature`)
3. Commit suas mudanças (`git commit -m 'Add some AmazingFeature'`)
4. Push para a branch (`git push origin feature/AmazingFeature`)
5. Abra um Pull Request

## 📄 Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.

## 🙏 Agradecimentos

- Comunidade de bug bounty hunters
- Desenvolvedores do Kali Linux
- Plataformas de bug bounty (HackerOne, Bugcrowd, etc.)
- Manus AI Platform

## 📞 Contato

- **Issues**: [GitHub Issues](https://github.com/seu-usuario/bugbounty-ai-hunter/issues)
- **Discussões**: [GitHub Discussions](https://github.com/seu-usuario/bugbounty-ai-hunter/discussions)

---

**Desenvolvido com 💚 por hackers, para hackers.**

*"The best defense is a good offense."*
