import { useAuth } from "@/_core/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { trpc } from "@/lib/trpc";
import { Terminal, Bug, Shield } from "lucide-react";
import { Link } from "wouter";

export default function Vulnerabilities() {
  const { user } = useAuth();
  const { data: vulnerabilities } = trpc.vulnerabilities.list.useQuery();

  const getSeverityColor = (severity: string) => {
    switch (severity) {
      case "critical": return "bg-destructive/20 text-destructive border-destructive";
      case "high": return "bg-orange-500/20 text-orange-500 border-orange-500";
      case "medium": return "bg-yellow-500/20 text-yellow-500 border-yellow-500";
      case "low": return "bg-blue-500/20 text-blue-500 border-blue-500";
      default: return "bg-muted text-muted-foreground border-muted";
    }
  };

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="border-b border-border bg-card text-card-foreground">
        <div className="container py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/">
              <Button variant="ghost" size="sm">← Voltar</Button>
            </Link>
            <div className="flex items-center gap-2">
              <Bug className="w-6 h-6 text-destructive" />
              <h1 className="text-xl font-bold">Vulnerabilidades</h1>
            </div>
          </div>
          <span className="text-sm text-muted-foreground">{user?.name || user?.email}</span>
        </div>
      </header>

      <main className="container py-8 space-y-8">
        <div>
          <h2 className="text-3xl font-bold">Vulnerabilidades Encontradas</h2>
          <p className="text-muted-foreground">Todas as falhas de segurança detectadas</p>
        </div>

        {vulnerabilities && vulnerabilities.length > 0 ? (
          <div className="space-y-4">
            {vulnerabilities.map((vuln) => (
              <Card key={vuln.id} className={`bg-card text-card-foreground border-l-4 ${getSeverityColor(vuln.severity)}`}>
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <CardTitle className="flex items-center gap-2">
                        <Shield className="w-5 h-5" />
                        {vuln.title}
                      </CardTitle>
                      <CardDescription className="mt-2">
                        {vuln.type} • {vuln.affectedUrl}
                      </CardDescription>
                    </div>
                    <div className="flex flex-col items-end gap-2">
                      <span className={`text-xs px-3 py-1 rounded font-medium ${getSeverityColor(vuln.severity)}`}>
                        {vuln.severity.toUpperCase()}
                      </span>
                      {vuln.cvssScore && (
                        <span className="text-xs text-muted-foreground">
                          CVSS: {vuln.cvssScore}
                        </span>
                      )}
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <h4 className="font-medium text-sm mb-2">Descrição:</h4>
                    <p className="text-sm text-muted-foreground">{vuln.description}</p>
                  </div>
                  
                  {vuln.poc && (
                    <div>
                      <h4 className="font-medium text-sm mb-2">Proof of Concept:</h4>
                      <pre className="bg-background p-3 rounded font-mono text-xs overflow-x-auto">
                        {vuln.poc}
                      </pre>
                    </div>
                  )}
                  
                  {vuln.remediation && (
                    <div>
                      <h4 className="font-medium text-sm mb-2">Remediação:</h4>
                      <p className="text-sm text-muted-foreground">{vuln.remediation}</p>
                    </div>
                  )}
                  
                  <div className="flex items-center justify-between pt-2 border-t border-border">
                    <span className={`text-xs px-2 py-1 rounded ${
                      vuln.status === "confirmed" ? "bg-primary/20 text-primary" :
                      vuln.status === "potential" ? "bg-yellow-500/20 text-yellow-500" :
                      "bg-muted text-muted-foreground"
                    }`}>
                      {vuln.status === "confirmed" ? "Confirmada" :
                       vuln.status === "potential" ? "Potencial" :
                       "Falso Positivo"}
                    </span>
                    <span className="text-xs text-muted-foreground">
                      {new Date(vuln.discoveredAt).toLocaleString("pt-BR")}
                    </span>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        ) : (
          <Card className="bg-card text-card-foreground">
            <CardContent className="py-12 text-center">
              <Bug className="w-16 h-16 mx-auto text-muted-foreground mb-4" />
              <h3 className="text-lg font-medium mb-2">Nenhuma vulnerabilidade encontrada</h3>
              <p className="text-muted-foreground mb-4">
                Inicie uma sessão de caça para detectar falhas de segurança
              </p>
              <Link href="/programs">
                <Button className="bg-primary text-primary-foreground">
                  Iniciar Nova Sessão
                </Button>
              </Link>
            </CardContent>
          </Card>
        )}
      </main>
    </div>
  );
}
