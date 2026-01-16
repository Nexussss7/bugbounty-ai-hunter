import { useState, useEffect, useRef } from "react";
import { useAuth } from "@/_core/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Textarea } from "@/components/ui/textarea";
import { trpc } from "@/lib/trpc";
import { Terminal, Send, Copy, Check, Loader2 } from "lucide-react";
import { Link, useParams } from "wouter";
import { toast } from "sonner";
import { Streamdown } from "streamdown";

export default function HuntingSession() {
  const { id } = useParams();
  const sessionId = parseInt(id || "0");
  const { user } = useAuth();
  const [message, setMessage] = useState("");
  const [isProcessing, setIsProcessing] = useState(false);
  const [copiedIndex, setCopiedIndex] = useState<number | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const { data: session } = trpc.sessions.getById.useQuery({ id: sessionId });
  const { data: history, refetch: refetchHistory } = trpc.hunting.getHistory.useQuery({ sessionId });
  const { data: vulnerabilities, refetch: refetchVulns } = trpc.vulnerabilities.bySession.useQuery({ sessionId });

  const chat = trpc.hunting.chat.useMutation({
    onSuccess: () => {
      refetchHistory();
      refetchVulns();
      setMessage("");
      setIsProcessing(false);
    },
    onError: (error) => {
      toast.error(`Erro: ${error.message}`);
      setIsProcessing(false);
    }
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [history]);

  useEffect(() => {
    textareaRef.current?.focus();
  }, []);

  const handleSendMessage = () => {
    if (!message.trim() || isProcessing) return;
    
    setIsProcessing(true);
    chat.mutate({
      sessionId,
      message: message.trim(),
      target: session?.target || ""
    });
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const copyToClipboard = (text: string, index: number) => {
    navigator.clipboard.writeText(text);
    setCopiedIndex(index);
    toast.success("Copiado!");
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
                <div key={msg.id} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                  <div className={`max-w-3xl w-full ${
                    msg.role === "user" 
                      ? "bg-primary/10 border-primary" 
                      : "bg-card border-border"
                  } border rounded-lg p-4`}>
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-xs font-medium text-muted-foreground uppercase">
                        {msg.role === "user" ? "👤 Você" : "🤖 AI Hunter"}
                      </span>
                      {msg.role === "assistant" && msg.content.includes("```") && (
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => {
                            const codeMatch = msg.content.match(/```(?:bash|sh)?\n([\s\S]*?)```/);
                            if (codeMatch) {
                              copyToClipboard(codeMatch[1].trim(), index);
                            }
                          }}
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
                    <div className="prose prose-sm max-w-none dark:prose-invert">
                      <Streamdown>{msg.content}</Streamdown>
                    </div>
                  </div>
                </div>
              ))
            ) : (
              <div className="flex flex-col items-center justify-center h-full text-center space-y-4">
                <Terminal className="w-16 h-16 text-muted-foreground" />
                <div>
                  <h3 className="text-lg font-medium mb-2">Sessão de Caça Iniciada</h3>
                  <p className="text-muted-foreground mb-4 max-w-md">
                    Descreva o alvo e o escopo para começar. A IA vai te guiar passo a passo na caça de vulnerabilidades.
                  </p>
                  <div className="text-sm text-muted-foreground bg-card p-4 rounded-lg max-w-md mx-auto text-left">
                    <p className="font-medium mb-2">Exemplo:</p>
                    <p className="italic">"Quero testar o site example.com. O escopo inclui *.example.com mas exclui admin.example.com. Vamos começar?"</p>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="border-t border-border bg-card p-4">
            <div className="flex gap-2">
              <Textarea
                ref={textareaRef}
                value={message}
                onChange={(e) => setMessage(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Digite sua mensagem... (Shift+Enter para nova linha, Enter para enviar)"
                rows={3}
                disabled={isProcessing}
                className="flex-1 resize-none bg-background text-foreground"
              />
              <Button
                onClick={handleSendMessage}
                disabled={!message.trim() || isProcessing}
                className="bg-primary text-primary-foreground self-end"
                size="icon"
              >
                {isProcessing ? (
                  <Loader2 className="w-5 h-5 animate-spin" />
                ) : (
                  <Send className="w-5 h-5" />
                )}
              </Button>
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              💡 Dica: Cole outputs do Kali Linux diretamente aqui para a IA analisar
            </p>
          </div>
        </div>

        {/* Sidebar - Vulnerabilities */}
        <div className="w-80 border-l border-border bg-card overflow-y-auto">
          <div className="p-4 space-y-4">
            <h3 className="font-bold text-lg flex items-center gap-2">
              <span className="text-destructive">🎯</span>
              Vulnerabilidades
            </h3>
            {vulnerabilities && vulnerabilities.length > 0 ? (
              <div className="space-y-3">
                {vulnerabilities.map((vuln) => (
                  <Card key={vuln.id} className="bg-background">
                    <CardHeader className="p-3">
                      <CardTitle className="text-sm flex items-center justify-between">
                        <span className="line-clamp-1">{vuln.type}</span>
                        <span className={`text-xs px-2 py-1 rounded flex-shrink-0 ${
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
