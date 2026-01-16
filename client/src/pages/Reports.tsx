import { useState } from "react";
import { useAuth } from "@/_core/hooks/useAuth";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { trpc } from "@/lib/trpc";
import { FileText, Download, Plus } from "lucide-react";
import { Link } from "wouter";
import { toast } from "sonner";
import { Streamdown } from "streamdown";

export default function Reports() {
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [selectedSessionId, setSelectedSessionId] = useState<string>("");
  const [reportTitle, setReportTitle] = useState("");
  const [viewingReport, setViewingReport] = useState<string | null>(null);

  const { data: reports, refetch } = trpc.reports.list.useQuery();
  const { data: sessions } = trpc.sessions.list.useQuery();
  
  const generateReport = trpc.reports.generate.useMutation({
    onSuccess: (data) => {
      toast.success("Relatório gerado com sucesso!");
      refetch();
      setOpen(false);
      setViewingReport(data.content);
      setReportTitle("");
      setSelectedSessionId("");
    },
    onError: (error) => {
      toast.error(`Erro ao gerar relatório: ${error.message}`);
    }
  });

  const handleGenerateReport = () => {
    if (!selectedSessionId || !reportTitle) {
      toast.error("Selecione uma sessão e defina um título");
      return;
    }

    generateReport.mutate({
      sessionId: parseInt(selectedSessionId),
      title: reportTitle
    });
  };

  const downloadReport = (content: string, title: string) => {
    const blob = new Blob([content], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${title.replace(/\s+/g, "_")}.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    toast.success("Relatório baixado!");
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
              <FileText className="w-6 h-6 text-primary" />
              <h1 className="text-xl font-bold">Relatórios</h1>
            </div>
          </div>
          <span className="text-sm text-muted-foreground">{user?.name || user?.email}</span>
        </div>
      </header>

      <main className="container py-8 space-y-8">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-3xl font-bold">Relatórios de Bug Bounty</h2>
            <p className="text-muted-foreground">Relatórios profissionais gerados pela IA</p>
          </div>
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button className="bg-primary text-primary-foreground">
                <Plus className="w-4 h-4 mr-2" />
                Gerar Relatório
              </Button>
            </DialogTrigger>
            <DialogContent className="bg-card text-card-foreground">
              <DialogHeader>
                <DialogTitle>Gerar Novo Relatório</DialogTitle>
                <DialogDescription>
                  Selecione uma sessão para gerar um relatório profissional
                </DialogDescription>
              </DialogHeader>
              <div className="space-y-4">
                <div>
                  <Label htmlFor="title">Título do Relatório</Label>
                  <Input
                    id="title"
                    value={reportTitle}
                    onChange={(e) => setReportTitle(e.target.value)}
                    placeholder="Ex: Relatório de Vulnerabilidades - Acme Corp"
                    className="bg-background text-foreground"
                  />
                </div>
                <div>
                  <Label htmlFor="session">Sessão</Label>
                  <Select value={selectedSessionId} onValueChange={setSelectedSessionId}>
                    <SelectTrigger className="bg-background text-foreground">
                      <SelectValue placeholder="Selecione uma sessão" />
                    </SelectTrigger>
                    <SelectContent className="bg-popover text-popover-foreground">
                      {sessions?.map((session) => (
                        <SelectItem key={session.id} value={session.id.toString()}>
                          {session.title}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="flex justify-end gap-2">
                  <Button variant="outline" onClick={() => setOpen(false)}>
                    Cancelar
                  </Button>
                  <Button
                    onClick={handleGenerateReport}
                    disabled={generateReport.isPending}
                    className="bg-primary text-primary-foreground"
                  >
                    {generateReport.isPending ? "Gerando..." : "Gerar Relatório"}
                  </Button>
                </div>
              </div>
            </DialogContent>
          </Dialog>
        </div>

        {viewingReport && (
          <Card className="bg-card text-card-foreground">
            <CardHeader>
              <div className="flex items-center justify-between">
                <CardTitle>Relatório Gerado</CardTitle>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => downloadReport(viewingReport, reportTitle || "report")}
                >
                  <Download className="w-4 h-4 mr-2" />
                  Baixar Markdown
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="prose prose-sm max-w-none dark:prose-invert bg-background p-6 rounded-lg">
                <Streamdown>{viewingReport}</Streamdown>
              </div>
            </CardContent>
          </Card>
        )}

        {reports && reports.length > 0 ? (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {reports.map((report) => (
              <Card key={report.id} className="bg-card text-card-foreground">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <FileText className="w-5 h-5 text-primary" />
                    {report.title}
                  </CardTitle>
                  <CardDescription>
                    {new Date(report.createdAt).toLocaleString("pt-BR")}
                  </CardDescription>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="flex gap-2">
                    <Button
                      variant="outline"
                      className="flex-1"
                      onClick={() => setViewingReport(report.content)}
                    >
                      Visualizar
                    </Button>
                    <Button
                      variant="outline"
                      onClick={() => downloadReport(report.content, report.title)}
                    >
                      <Download className="w-4 h-4" />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        ) : (
          <Card className="bg-card text-card-foreground">
            <CardContent className="py-12 text-center">
              <FileText className="w-16 h-16 mx-auto text-muted-foreground mb-4" />
              <h3 className="text-lg font-medium mb-2">Nenhum relatório gerado</h3>
              <p className="text-muted-foreground mb-4">
                Gere relatórios profissionais das suas sessões de caça
              </p>
              <Button onClick={() => setOpen(true)} className="bg-primary text-primary-foreground">
                <Plus className="w-4 h-4 mr-2" />
                Gerar Primeiro Relatório
              </Button>
            </CardContent>
          </Card>
        )}
      </main>
    </div>
  );
}
