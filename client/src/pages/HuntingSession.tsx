import { useState, useEffect, useRef } from "react";
import { useAuth } from "@/_core/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { trpc } from "@/lib/trpc";
import { Terminal, Send, Copy, Check } from "lucide-react";
import { Link, useParams } from "wouter";
import { toast } from "sonner";
import { Streamdown } from "streamdown";

export default function HuntingSession() {
  const { id } = useParams();
  const sessionId = parseInt(id || "0");
  const { user } = useAuth();
  const [output, setOutput] = useState("");
  const [isGenerating, setIsGenerating] = useState(false);
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const { data: session } = trpc.sessions.getById.useQuery({ id: sessionId });
  const { data: history, refetch: refetchHistory } = trpc.hunting.getHistory.useQuery({ sessionId });
  const { data: vulnerabilities, refetch: refetchVulns } = trpc.vulnerabilities.bySession.useQuery({ sessionId });

  const generateCommand = trpc.hunting.generateCommand.useMutation({
    onSuccess: () => {
      refetchHistory();
      setIsGenerating(false);
    },
    onError: (error) => {
      toast.error(`Erro ao gerar comando: ${error.message}`);
      setIsGenerating(false);
    }
  });

  const submitOutput = trpc.hunting.submitOutput.useMutation({
    onSuccess: (data) => {
      refetchHistory();
      refetchVulns();
      setOutput("");
      if (data.vulnerabilityDetected) {
        toast.success("🎯 Vulnerabilidade detectada!");
      }
    },
    onError: (error) => {
      toast.error(`Erro ao analisar output: ${error.message}`);
    }
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [history]);

  const handleGenerateCommand = () => {
    if (!session) return;
    setIsGenerating(true);
    generateCommand.mutate({
      sessionId,
      target: session.target,
      scope: session.programId ? { inScope: [session.target], outOfScope: [] } : { inScope: [session.target], outOfScope: [] }
    });
  };

  const handleSubmitOutput = () => {
    if (!output.trim() || !history) return;
    
    const lastCommand = [...history].reverse().find(msg => msg.messageType === "command");
    if (!lastCommand) {
      toast.error("Nenhum comando encontrado");
      return;
    }

    submitOutput.mutate({
      sessionId,
      command: lastCommand.content,
      output: output.trim(),
      target: session?.target || ""
    });
  };

  const copyToClipboard = (text: string, index: number) => {
    navigator.clipboard.writeText(text);
    setCopiedIndex(index);
    toast.success("Comando copiado!");
    setTimeout(() => setCopiedIndex(null), 2000);
  };

  if (!session) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background text-foreground">
        <div className="text-primary animate-pulse">Carregando sessão...</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background text-foreground flex flex-col">
      <header className="border-b border-border bg-card text-card-foreground">
        <div className="container py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/">
              <Button variant="ghost" size="sm">← Voltar</Button>
            </Link>
            <div className="flex items-center gap-2">
              <Terminal className="w-6 h-6 text-primary" />
              <div>
                <h1 className="text-xl font-bold text-primary">{session.title}</h1>
                <p className="text-sm text-muted-foreground">{session.target}</p>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <span className={`text-xs px-3 py-1 rounded ${
              session.status === "active" ? "bg-primary/20 text-primary" :
              session.status === "completed" ? "bg-green-500/20 text-green-500" :
              "bg-muted text-muted-foreground"
            }`}>
              {session.status}
            </span>
            <span className="text-sm text-muted-foreground">{user?.name || user?.email}</span>
          </div>
        </div>
      </header>

      <div className="flex-1 flex overflow-hidden">
        {/* Chat Area */}
        <div className="flex-1 flex flex-col">
          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4">
            {history && history.length > 0 ? (
              history.map((msg, index) => (
                <div key={msg.id} className={`flex ${msg.role === "assistant" ? "justify-start" : "justify-end"}`}>
                  <div className={`max-w-3xl w-full ${
                    msg.messageType === "command" ? "bg-primary/10 border-primary" :
                    msg.messageType === "output" ? "bg-secondary/50 border-secondary" :
                    "bg-card border-border"
                  } border rounded-lg p-4`}>
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-medium text-muted-foreground uppercase">
                        {msg.messageType === "command" ? "🔧 Comando Gerado" :
                         msg.messageType === "output" ? "📤 Output do Kali" :
                         msg.messageType === "analysis" ? "🔍 Análise" :
                         "📝 Descrição"}
                      </span>
                      {msg.messageType === "command" && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => copyToClipboard(msg.content, index)}
                          className="h-6 px-2"
                        >
                          {copiedIndex === index ? (
                            <Check className="w-3 h-3 text-primary" />
                          ) : (
                            <Copy className="w-3 h-3" />
                          )}
                        </Button>
                      )}
                    </div>
                    {msg.messageType === "command" ? (
                      <pre className="bg-background p-3 rounded font-mono text-sm text-primary overflow-x-auto">
                        {msg.content}
                      </pre>
                    ) : msg.messageType === "output" ? (
                      <pre className="bg-background p-3 rounded font-mono text-xs overflow-x-auto max-h-96">
                        {msg.content}
                      </pre>
                    ) : (
                      <div className="prose prose-sm max-w-none dark:prose-invert">
                        <Streamdown>{msg.content}</Streamdown>
                      </div>
                    )}
                  </div>
                </div>
              ))
            ) : (
              <div className="flex flex-col items-center justify-center h-full text-center space-y-4">
                <Terminal className="w-16 h-16 text-muted-foreground" />
                <div>
                  <h3 className="text-lg font-medium mb-2">Sessão de Caça Iniciada</h3>
                  <p className="text-muted-foreground mb-4">
                    Clique em "Gerar Comando" para começar a caça de vulnerabilidades
                  </p>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="border-t border-border bg-card p-4 space-y-4">
            <div className="flex gap-2">
              <Button
                onClick={handleGenerateCommand}
                disabled={isGenerating || generateCommand.isPending}
                className="bg-primary text-primary-foreground"
              >
                {isGenerating || generateCommand.isPending ? "Gerando..." : "Gerar Próximo Comando"}
              </Button>
            </div>
            
            <div className="space-y-2">
              <label className="text-sm font-medium text-muted-foreground">
                Cole o output do Kali Linux aqui:
              </label>
              <Textarea
                value={output}
                onChange={(e) => setOutput(e.target.value)}
                placeholder="Cole o resultado do comando executado no Kali Linux..."
                rows={6}
                className="font-mono text-xs bg-background text-foreground"
              />
              <Button
                onClick={handleSubmitOutput}
                disabled={!output.trim() || submitOutput.isPending}
                className="w-full bg-primary text-primary-foreground"
              >
                <Send className="w-4 h-4 mr-2" />
                {submitOutput.isPending ? "Analisando..." : "Enviar Output"}
              </Button>
            </div>
          </div>
        </div>

        {/* Sidebar - Vulnerabilities */}
        <div className="w-80 border-l border-border bg-card overflow-y-auto">
          <div className="p-4 space-y-4">
            <h3 className="font-bold text-lg">Vulnerabilidades Encontradas</h3>
            {vulnerabilities && vulnerabilities.length > 0 ? (
              <div className="space-y-3">
                {vulnerabilities.map((vuln) => (
                  <Card key={vuln.id} className="bg-background">
                    <CardHeader className="p-3">
                      <CardTitle className="text-sm flex items-center justify-between">
                        <span>{vuln.type}</span>
                        <span className={`text-xs px-2 py-1 rounded ${
                          vuln.severity === "critical" ? "bg-destructive/20 text-destructive" :
                          vuln.severity === "high" ? "bg-orange-500/20 text-orange-500" :
                          vuln.severity === "medium" ? "bg-yellow-500/20 text-yellow-500" :
                          "bg-blue-500/20 text-blue-500"
                        }`}>
                          {vuln.severity}
                        </span>
                      </CardTitle>
                    </CardHeader>
                    <CardContent className="p-3 pt-0">
                      <p className="text-xs text-muted-foreground line-clamp-3">
                        {vuln.description}
                      </p>
                    </CardContent>
                  </Card>
                ))}
              </div>
            ) : (
              <p className="text-sm text-muted-foreground text-center py-8">
                Nenhuma vulnerabilidade detectada ainda
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
