import { useState } from "react";
import { useAuth } from "@/_core/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { trpc } from "@/lib/trpc";
import { Terminal, Plus, Trash2 } from "lucide-react";
import { Link, useLocation } from "wouter";
import { toast } from "sonner";

export default function Programs() {
  const { user } = useAuth();
  const [, setLocation] = useLocation();
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [inScope, setInScope] = useState("");
  const [outOfScope, setOutOfScope] = useState("");
  const [platform, setPlatform] = useState("");
  const [url, setUrl] = useState("");

  const { data: programs, refetch } = trpc.programs.list.useQuery();
  const createProgram = trpc.programs.create.useMutation({
    onSuccess: () => {
      toast.success("Programa criado com sucesso!");
      refetch();
      setOpen(false);
      resetForm();
    },
    onError: (error) => {
      toast.error(`Erro ao criar programa: ${error.message}`);
    }
  });

  const createSession = trpc.sessions.create.useMutation({
    onSuccess: (data) => {
      toast.success("Sessão iniciada!");
      setLocation(`/session/${data.sessionId}`);
    },
    onError: (error) => {
      toast.error(`Erro ao criar sessão: ${error.message}`);
    }
  });

  const resetForm = () => {
    setName("");
    setDescription("");
    setInScope("");
    setOutOfScope("");
    setPlatform("");
    setUrl("");
  };

  const handleCreateProgram = () => {
    if (!name || !inScope) {
      toast.error("Nome e escopo in-scope são obrigatórios");
      return;
    }

    createProgram.mutate({
      name,
      description,
      scope: {
        inScope: inScope.split("\n").filter(s => s.trim()),
        outOfScope: outOfScope.split("\n").filter(s => s.trim())
      },
      platform,
      url
    });
  };

  const handleStartSession = (programId: number, programName: string, target: string) => {
    createSession.mutate({
      programId,
      title: `Caça em ${programName}`,
      target
    });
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
              <Terminal className="w-6 h-6 text-primary" />
              <h1 className="text-xl font-bold text-primary">Programas de Bug Bounty</h1>
            </div>
          </div>
          <span className="text-sm text-muted-foreground">{user?.name || user?.email}</span>
        </div>
      </header>

      <main className="container py-8 space-y-8">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-3xl font-bold">Meus Programas</h2>
            <p className="text-muted-foreground">Gerencie programas e inicie sessões de caça</p>
          </div>
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button className="bg-primary text-primary-foreground">
                <Plus className="w-4 h-4 mr-2" />
                Novo Programa
              </Button>
            </DialogTrigger>
            <DialogContent className="max-w-2xl bg-card text-card-foreground">
              <DialogHeader>
                <DialogTitle>Criar Novo Programa</DialogTitle>
                <DialogDescription>
                  Defina o programa de bug bounty e seu escopo
                </DialogDescription>
              </DialogHeader>
              <div className="space-y-4">
                <div>
                  <Label htmlFor="name">Nome do Programa *</Label>
                  <Input
                    id="name"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Ex: Acme Corp Bug Bounty"
                    className="bg-background text-foreground"
                  />
                </div>
                <div>
                  <Label htmlFor="description">Descrição</Label>
                  <Textarea
                    id="description"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Descrição do programa..."
                    className="bg-background text-foreground"
                  />
                </div>
                <div>
                  <Label htmlFor="inScope">In-Scope (um por linha) *</Label>
                  <Textarea
                    id="inScope"
                    value={inScope}
                    onChange={(e) => setInScope(e.target.value)}
                    placeholder="*.example.com&#10;api.example.com&#10;192.168.1.0/24"
                    rows={4}
                    className="font-mono bg-background text-foreground"
                  />
                </div>
                <div>
                  <Label htmlFor="outOfScope">Out-of-Scope (um por linha)</Label>
                  <Textarea
                    id="outOfScope"
                    value={outOfScope}
                    onChange={(e) => setOutOfScope(e.target.value)}
                    placeholder="admin.example.com&#10;*.internal.example.com"
                    rows={4}
                    className="font-mono bg-background text-foreground"
                  />
                </div>
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <Label htmlFor="platform">Plataforma</Label>
                    <Input
                      id="platform"
                      value={platform}
                      onChange={(e) => setPlatform(e.target.value)}
                      placeholder="HackerOne, Bugcrowd, etc."
                      className="bg-background text-foreground"
                    />
                  </div>
                  <div>
                    <Label htmlFor="url">URL do Programa</Label>
                    <Input
                      id="url"
                      value={url}
                      onChange={(e) => setUrl(e.target.value)}
                      placeholder="https://..."
                      className="bg-background text-foreground"
                    />
                  </div>
                </div>
                <div className="flex justify-end gap-2">
                  <Button variant="outline" onClick={() => setOpen(false)}>
                    Cancelar
                  </Button>
                  <Button onClick={handleCreateProgram} disabled={createProgram.isPending} className="bg-primary text-primary-foreground">
                    {createProgram.isPending ? "Criando..." : "Criar Programa"}
                  </Button>
                </div>
              </div>
            </DialogContent>
          </Dialog>
        </div>

        {programs && programs.length > 0 ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {programs.map((program) => (
              <Card key={program.id} className="bg-card text-card-foreground">
                <CardHeader>
                  <CardTitle>{program.name}</CardTitle>
                  {program.description && (
                    <CardDescription>{program.description}</CardDescription>
                  )}
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground mb-2">In-Scope:</p>
                    <div className="bg-background p-3 rounded-md font-mono text-xs space-y-1">
                      {(program.scope as { inScope: string[]; outOfScope: string[] }).inScope.map((item, i) => (
                        <div key={i} className="text-primary">✓ {item}</div>
                      ))}
                    </div>
                  </div>
                  {(program.scope as { inScope: string[]; outOfScope: string[] }).outOfScope.length > 0 && (
                    <div>
                      <p className="text-sm font-medium text-muted-foreground mb-2">Out-of-Scope:</p>
                      <div className="bg-background p-3 rounded-md font-mono text-xs space-y-1">
                        {(program.scope as { inScope: string[]; outOfScope: string[] }).outOfScope.map((item, i) => (
                          <div key={i} className="text-destructive">✗ {item}</div>
                        ))}
                      </div>
                    </div>
                  )}
                  <div className="flex gap-2">
                    <Button
                      onClick={() => handleStartSession(
                        program.id,
                        program.name,
                        (program.scope as { inScope: string[] }).inScope[0] || ""
                      )}
                      disabled={createSession.isPending}
                      className="flex-1 bg-primary text-primary-foreground"
                    >
                      Iniciar Sessão de Caça
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        ) : (
          <Card className="bg-card text-card-foreground">
            <CardContent className="py-12 text-center">
              <Terminal className="w-16 h-16 mx-auto text-muted-foreground mb-4" />
              <h3 className="text-lg font-medium mb-2">Nenhum programa cadastrado</h3>
              <p className="text-muted-foreground mb-4">
                Crie seu primeiro programa de bug bounty para começar
              </p>
              <Button onClick={() => setOpen(true)} className="bg-primary text-primary-foreground">
                <Plus className="w-4 h-4 mr-2" />
                Criar Primeiro Programa
              </Button>
            </CardContent>
          </Card>
        )}
      </main>
    </div>
  );
}
