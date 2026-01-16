import { GoogleGenerativeAI } from "@google/generative-ai";

const genAI = new GoogleGenerativeAI(process.env.GEMINI_API_KEY || "");

export interface VulnerabilityKnowledge {
  name: string;
  description: string;
  commonTools: string[];
  detectionPatterns: string[];
}

// Base de conhecimento de vulnerabilidades
export const VULNERABILITY_KNOWLEDGE: VulnerabilityKnowledge[] = [
  {
    name: "SQL Injection",
    description: "Injeção de código SQL malicioso em queries do banco de dados",
    commonTools: ["sqlmap", "havij", "jSQL Injection"],
    detectionPatterns: ["error messages", "time-based blind", "boolean-based blind", "union-based"]
  },
  {
    name: "Cross-Site Scripting (XSS)",
    description: "Injeção de scripts maliciosos em páginas web",
    commonTools: ["XSStrike", "Dalfox", "XSSer"],
    detectionPatterns: ["reflected XSS", "stored XSS", "DOM-based XSS"]
  },
  {
    name: "Cross-Site Request Forgery (CSRF)",
    description: "Força usuários autenticados a executar ações não intencionais",
    commonTools: ["Burp Suite", "OWASP ZAP"],
    detectionPatterns: ["missing CSRF tokens", "predictable tokens", "no SameSite cookie"]
  },
  {
    name: "Remote Code Execution (RCE)",
    description: "Execução de código arbitrário no servidor",
    commonTools: ["Metasploit", "commix", "exploit-db"],
    detectionPatterns: ["command injection", "deserialization", "file upload bypass"]
  },
  {
    name: "Server-Side Request Forgery (SSRF)",
    description: "Força o servidor a fazer requisições não autorizadas",
    commonTools: ["SSRFmap", "Gopherus"],
    detectionPatterns: ["internal network access", "cloud metadata exposure", "port scanning"]
  },
  {
    name: "XML External Entity (XXE)",
    description: "Exploração de parsers XML mal configurados",
    commonTools: ["Burp Suite", "XXEinjector"],
    detectionPatterns: ["file disclosure", "SSRF via XXE", "denial of service"]
  },
  {
    name: "Local File Inclusion (LFI)",
    description: "Leitura de arquivos locais do servidor",
    commonTools: ["LFISuite", "Kadimus"],
    detectionPatterns: ["directory traversal", "log poisoning", "wrapper exploitation"]
  },
  {
    name: "Remote File Inclusion (RFI)",
    description: "Inclusão de arquivos remotos maliciosos",
    commonTools: ["RFI Scanner", "Fimap"],
    detectionPatterns: ["remote code execution", "shell upload"]
  },
  {
    name: "Authentication Bypass",
    description: "Contornar mecanismos de autenticação",
    commonTools: ["Hydra", "Medusa", "Burp Suite"],
    detectionPatterns: ["weak passwords", "session fixation", "JWT vulnerabilities"]
  },
  {
    name: "Insecure Direct Object Reference (IDOR)",
    description: "Acesso não autorizado a objetos através de referências diretas",
    commonTools: ["Burp Suite", "Autorize"],
    detectionPatterns: ["predictable IDs", "missing authorization", "horizontal privilege escalation"]
  },
  {
    name: "Security Misconfiguration",
    description: "Configurações de segurança inadequadas",
    commonTools: ["Nikto", "Nmap", "WPScan"],
    detectionPatterns: ["default credentials", "directory listing", "verbose errors", "outdated software"]
  },
  {
    name: "Sensitive Data Exposure",
    description: "Exposição de dados sensíveis",
    commonTools: ["DirBuster", "Gobuster", "waybackurls"],
    detectionPatterns: ["unencrypted data", "weak encryption", "exposed backups", "git exposure"]
  }
];

export async function analyzeTargetAndGenerateCommand(
  target: string,
  scope: { inScope: string[]; outOfScope: string[] },
  conversationHistory: Array<{ role: string; content: string }>,
  attackVectorsTested: string[]
): Promise<{ command: string; explanation: string; attackVector: string }> {
  const model = genAI.getGenerativeModel({ model: "gemini-2.0-flash-exp" });

  const systemPrompt = `Você é um especialista em segurança ofensiva e bug bounty hunting. Sua missão é guiar uma caça profunda e sistemática de vulnerabilidades usando Kali Linux.

BASE DE CONHECIMENTO DE VULNERABILIDADES:
${VULNERABILITY_KNOWLEDGE.map(v => `- ${v.name}: ${v.description}\n  Ferramentas: ${v.commonTools.join(", ")}\n  Padrões: ${v.detectionPatterns.join(", ")}`).join("\n\n")}

REGRAS:
1. Gere APENAS UM comando Kali Linux por vez
2. Seja progressivo: comece com reconhecimento, depois enumeração, depois exploração
3. Analise o histórico da conversa para entender o contexto atual
4. Nunca repita comandos já executados
5. Adapte-se aos resultados anteriores
6. Respeite o escopo definido
7. Seja específico e técnico
8. Sempre explique o propósito do comando

VETORES DE ATAQUE JÁ TESTADOS:
${attackVectorsTested.length > 0 ? attackVectorsTested.join(", ") : "Nenhum ainda"}

TARGET: ${target}
ESCOPO IN-SCOPE: ${scope.inScope.join(", ")}
ESCOPO OUT-OF-SCOPE: ${scope.outOfScope.join(", ")}

Responda SEMPRE em formato JSON:
{
  "command": "comando exato do Kali Linux",
  "explanation": "explicação técnica do que o comando faz e por que é relevante",
  "attackVector": "nome do vetor de ataque sendo testado (ex: SQL Injection, XSS, etc.)"
}`;

  const conversationContext = conversationHistory.map(msg => 
    `${msg.role === "user" ? "OUTPUT DO COMANDO" : "COMANDO GERADO"}: ${msg.content}`
  ).join("\n\n");

  const prompt = `${systemPrompt}\n\nHISTÓRICO DA CONVERSA:\n${conversationContext}\n\nGere o próximo comando apropriado para continuar a caça de vulnerabilidades.`;

  const result = await model.generateContent(prompt);
  const response = result.response.text();
  
  // Parse JSON response
  const jsonMatch = response.match(/\{[\s\S]*\}/);
  if (!jsonMatch) {
    throw new Error("Resposta da IA não está em formato JSON válido");
  }
  
  const parsed = JSON.parse(jsonMatch[0]);
  return {
    command: parsed.command,
    explanation: parsed.explanation,
    attackVector: parsed.attackVector
  };
}

export async function analyzeCommandOutput(
  command: string,
  output: string,
  target: string
): Promise<{
  vulnerabilityDetected: boolean;
  vulnerability?: {
    type: string;
    severity: "critical" | "high" | "medium" | "low" | "info";
    description: string;
    poc: string;
    remediation: string;
    cvssScore?: string;
  };
  nextSteps: string;
}> {
  const model = genAI.getGenerativeModel({ model: "gemini-2.0-flash-exp" });

  const prompt = `Você é um especialista em análise de vulnerabilidades. Analise o output do comando executado e determine se alguma vulnerabilidade foi encontrada.

COMANDO EXECUTADO: ${command}
TARGET: ${target}

OUTPUT DO COMANDO:
${output}

Analise cuidadosamente o output e responda em formato JSON:
{
  "vulnerabilityDetected": true/false,
  "vulnerability": {
    "type": "tipo da vulnerabilidade (ex: SQL Injection, XSS, etc.)",
    "severity": "critical/high/medium/low/info",
    "description": "descrição técnica detalhada da vulnerabilidade",
    "poc": "proof of concept - como reproduzir",
    "remediation": "recomendações de correção",
    "cvssScore": "score CVSS se aplicável (ex: 9.8)"
  },
  "nextSteps": "sugestão do que fazer a seguir (continuar testando, confirmar vulnerabilidade, etc.)"
}

Se nenhuma vulnerabilidade foi detectada, defina vulnerabilityDetected como false e omita o campo vulnerability.`;

  const result = await model.generateContent(prompt);
  const response = result.response.text();
  
  const jsonMatch = response.match(/\{[\s\S]*\}/);
  if (!jsonMatch) {
    throw new Error("Resposta da IA não está em formato JSON válido");
  }
  
  return JSON.parse(jsonMatch[0]);
}

export async function generateVulnerabilityReport(
  sessionId: number,
  vulnerabilities: Array<{
    title: string;
    type: string;
    severity: string;
    description: string;
    poc: string;
    affectedUrl: string;
    remediation: string;
    cvssScore?: string;
  }>,
  target: string
): Promise<string> {
  const model = genAI.getGenerativeModel({ model: "gemini-2.0-flash-exp" });

  const prompt = `Gere um relatório profissional de bug bounty em formato Markdown.

TARGET: ${target}
VULNERABILIDADES ENCONTRADAS: ${vulnerabilities.length}

DETALHES DAS VULNERABILIDADES:
${vulnerabilities.map((v, i) => `
${i + 1}. ${v.title}
   Tipo: ${v.type}
   Severidade: ${v.severity}
   CVSS: ${v.cvssScore || "N/A"}
   URL Afetada: ${v.affectedUrl}
   Descrição: ${v.description}
   POC: ${v.poc}
   Remediação: ${v.remediation}
`).join("\n")}

Crie um relatório completo e profissional seguindo as melhores práticas de bug bounty, incluindo:
1. Executive Summary
2. Detalhes técnicos de cada vulnerabilidade
3. Proof of Concept para cada uma
4. Impacto e severidade
5. Recomendações de correção
6. Timeline de descoberta

Use Markdown formatado profissionalmente.`;

  const result = await model.generateContent(prompt);
  return result.response.text();
}
