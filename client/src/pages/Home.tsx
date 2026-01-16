import { useAuth } from "@/_core/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { getLoginUrl } from "@/const";
import { trpc } from "@/lib/trpc";
import { Terminal, Shield, FileText, Bug, Plus } from "lucide-react";
import { Link } from "wouter";

export default function Home() {
  const { user, isAuthenticated, loading } = useAuth();
  const { data: sessions } = trpc.sessions.list.useQuery(undefined, { enabled: isAuthenticated });
  const { data: vulnerabilities } = trpc.vulnerabilities.list.useQuery(undefined, { enabled: isAuthenticated });
  const { data: programs } = trpc.programs.list.useQuery(undefined, { enabled: isAuthenticated });

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background text-foreground">
        <div className="text-primary animate-pulse">Loading...</div>
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center p-4 bg-background text-foreground">
        <div className="max-w-2xl w-full space-y-8 text-center">
          <div className="space-y-4">
            <Terminal className="w-20 h-20 mx-auto text-primary" />
            <h1 className="text-4xl font-bold text-primary">BugBounty AI Hunter</h1>
            <p className="text-xl text-muted-foreground">
              Plataforma de IA para caça profunda de vulnerabilidades via Kali Linux
            </p>
          </div>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-left">
            <Card className="bg-card text-card-foreground">
              <CardHeader>
                <Shield className="w-8 h-8 text-primary mb-2" />
                <CardTitle className="text-lg">Caça Inteligente</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">
                  IA gera comandos Kali Linux passo a passo para caça sistemática de vulnerabilidades
                </p>
              </CardContent>
            </Card>
            
            <Card className="bg-card text-card-foreground">
              <CardHeader>
                <Bug className="w-8 h-8 text-destructive mb-2" />
                <CardTitle className="text-lg">Análise Profunda</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">
                  Detecção automática de SQL Injection, XSS, CSRF, RCE, SSRF e mais
                </p>
              </CardContent>
            </Card>
            
            <Card className="bg-card text-card-foreground">
              <CardHeader>
                <FileText className="w-8 h-8 text-primary mb-2" />
                <CardTitle className="text-lg">Relatórios Pro</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground">
                  Geração automática de relatórios profissionais de bug bounty
                </p>
              </CardContent>
            </Card>
          </div>

          <Button asChild size="lg" className="text-lg px-8 bg-primary text-primary-foreground">
            <a href={getLoginUrl()}>Iniciar Caça</a>
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background text-foreground">
      <header className="border-b border-border bg-card text-card-foreground">
        <div className="container py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Terminal className="w-6 h-6 text-primary" />
            <h1 className="text-xl font-bold text-primary">BugBounty AI Hunter</h1>
          </div>
          <div className="flex items-center gap-4">
            <span className="text-sm text-muted-foreground">{user?.name || user?.email}</span>
          </div>
        </div>
      </header>

      <main className="container py-8 space-y-8">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-3xl font-bold">Dashboard</h2>
            <p className="text-muted-foreground">Visão geral das suas sessões de caça</p>
          </div>
          <Link href="/programs">
            <Button className="bg-primary text-primary-foreground">
              <Plus className="w-4 h-4 mr-2" />
              Nova Sessão
            </Button>
          </Link>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <Card className="bg-card text-card-foreground">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Sessões Ativas</CardTitle>
              <Terminal className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-primary">
                {sessions?.filter(s => s.status === "active").length || 0}
              </div>
            </CardContent>
          </Card>

          <Card className="bg-card text-card-foreground">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Vulnerabilidades</CardTitle>
              <Bug className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold text-destructive">
                {vulnerabilities?.length || 0}
              </div>
            </CardContent>
          </Card>

          <Card className="bg-card text-card-foreground">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
              <CardTitle className="text-sm font-medium">Programas</CardTitle>
              <Shield className="h-4 w-4 text-muted-foreground" />
            </CardHeader>
            <CardContent>
              <div className="text-2xl font-bold">
                {programs?.length || 0}
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card className="bg-card text-card-foreground">
            <CardHeader>
              <CardTitle>Sessões Recentes</CardTitle>
              <CardDescription>Últimas sessões de caça de vulnerabilidades</CardDescription>
            </CardHeader>
            <CardContent>
              {sessions && sessions.length > 0 ? (
                <div className="space-y-4">
                  {sessions.slice(0, 5).map((session) => (
                    <Link key={session.id} href={`/session/${session.id}`}>
                      <div className="flex items-center justify-between p-3 rounded-lg border border-border hover:bg-accent text-accent-foreground cursor-pointer transition-colors">
                        <div>
                          <p className="font-medium">{session.title}</p>
                          <p className="text-sm text-muted-foreground">{session.target}</p>
                        </div>
                        <span className={`text-xs px-2 py-1 rounded ${
                          session.status === "active" ? "bg-primary/20 text-primary" :
                          session.status === "completed" ? "bg-green-500/20 text-green-500" :
                          "bg-muted text-muted-foreground"
                        }`}>
                          {session.status}
                        </span>
                      </div>
                    </Link>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted-foreground text-center py-8">
                  Nenhuma sessão ainda. Crie uma nova sessão para começar.
                </p>
              )}
            </CardContent>
          </Card>

          <Card className="bg-card text-card-foreground">
            <CardHeader>
              <CardTitle>Vulnerabilidades Críticas</CardTitle>
              <CardDescription>Falhas de segurança encontradas</CardDescription>
            </CardHeader>
            <CardContent>
              {vulnerabilities && vulnerabilities.length > 0 ? (
                <div className="space-y-4">
                  {vulnerabilities.slice(0, 5).map((vuln) => (
                    <div key={vuln.id} className="p-3 rounded-lg border border-border">
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <p className="font-medium">{vuln.title}</p>
                          <p className="text-sm text-muted-foreground">{vuln.type}</p>
                        </div>
                        <span className={`text-xs px-2 py-1 rounded ${
                          vuln.severity === "critical" ? "bg-destructive/20 text-destructive" :
                          vuln.severity === "high" ? "bg-orange-500/20 text-orange-500" :
                          vuln.severity === "medium" ? "bg-yellow-500/20 text-yellow-500" :
                          "bg-blue-500/20 text-blue-500"
                        }`}>
                          {vuln.severity}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-muted-foreground text-center py-8">
                  Nenhuma vulnerabilidade detectada ainda.
                </p>
              )}
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
