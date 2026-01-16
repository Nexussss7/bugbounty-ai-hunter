import { z } from "zod";
import { COOKIE_NAME } from "@shared/const";
import { getSessionCookieOptions } from "./_core/cookies";
import { systemRouter } from "./_core/systemRouter";
import { publicProcedure, protectedProcedure, router } from "./_core/trpc";
import * as db from "./db";
import { analyzeTargetAndGenerateCommand, analyzeCommandOutput, generateVulnerabilityReport } from "./ai-hunter";

export const appRouter = router({
    // if you need to use socket.io, read and register route in server/_core/index.ts, all api should start with '/api/' so that the gateway can route correctly
  system: systemRouter,
  auth: router({
    me: publicProcedure.query(opts => opts.ctx.user),
    logout: publicProcedure.mutation(({ ctx }) => {
      const cookieOptions = getSessionCookieOptions(ctx.req);
      ctx.res.clearCookie(COOKIE_NAME, { ...cookieOptions, maxAge: -1 });
      return {
        success: true,
      } as const;
    }),
  }),

  // Programs
  programs: router({
    create: protectedProcedure
      .input(z.object({
        name: z.string(),
        description: z.string().optional(),
        scope: z.object({
          inScope: z.array(z.string()),
          outOfScope: z.array(z.string())
        }),
        platform: z.string().optional(),
        url: z.string().optional()
      }))
      .mutation(async ({ ctx, input }) => {
        await db.createProgram({
          userId: ctx.user.id,
          ...input
        });
        return { success: true };
      }),

    list: protectedProcedure.query(async ({ ctx }) => {
      return await db.getProgramsByUserId(ctx.user.id);
    }),

    getById: protectedProcedure
      .input(z.object({ id: z.number() }))
      .query(async ({ input }) => {
        return await db.getProgramById(input.id);
      })
  }),

  // Sessions
  sessions: router({
    create: protectedProcedure
      .input(z.object({
        programId: z.number().optional(),
        title: z.string(),
        target: z.string()
      }))
      .mutation(async ({ ctx, input }) => {
        const result = await db.createSession({
          userId: ctx.user.id,
          programId: input.programId,
          title: input.title,
          target: input.target,
          status: "active"
        });
        return { success: true, sessionId: result[0].insertId };
      }),

    list: protectedProcedure.query(async ({ ctx }) => {
      return await db.getSessionsByUserId(ctx.user.id);
    }),

    getById: protectedProcedure
      .input(z.object({ id: z.number() }))
      .query(async ({ input }) => {
        return await db.getSessionById(input.id);
      }),

    updateStatus: protectedProcedure
      .input(z.object({
        id: z.number(),
        status: z.enum(["active", "paused", "completed", "archived"])
      }))
      .mutation(async ({ input }) => {
        await db.updateSessionStatus(input.id, input.status);
        return { success: true };
      })
  }),

  // Chat/Hunting
  hunting: router({
    chat: protectedProcedure
      .input(z.object({
        sessionId: z.number(),
        message: z.string(),
        target: z.string()
      }))
      .mutation(async ({ input, ctx }) => {
        const { sessionId, message, target } = input;
        
        // Salvar mensagem do usuário
        await db.createChatMessage({
          sessionId,
          role: "user",
          content: message,
          messageType: "chat"
        });
        
        // Buscar histórico
        const history = await db.getChatMessagesBySessionId(sessionId);
        const session = await db.getSessionById(sessionId);
        
        if (!session) {
          throw new Error("Sessão não encontrada");
        }
        
        // Determinar se é descrição inicial, output ou pergunta
        const isLikelyOutput = message.length > 200 || 
          message.includes("PORT") || 
          message.includes("open") || 
          message.includes("closed") ||
          message.includes("filtered") ||
          message.includes("Starting") ||
          message.includes("Nmap") ||
          message.includes("scan");
        
        let aiResponse: string;
        
        if (isLikelyOutput && history.length > 1) {
          // É um output, analisar
          const lastAssistantMsg = [...history].reverse().find(h => h.role === "assistant");
          const lastCommand = lastAssistantMsg?.content.match(/```(?:bash|sh)?\n([\s\S]*?)```/)?.[1]?.trim() || "";
          
          const analysis = await analyzeCommandOutput(lastCommand, message, target);
          
          if (analysis.vulnerabilityDetected && analysis.vulnerability) {
            await db.createVulnerability({
              sessionId,
              programId: session.programId,
              userId: ctx.user.id,
              title: `${analysis.vulnerability.type} encontrado`,
              type: analysis.vulnerability.type,
              severity: analysis.vulnerability.severity,
              status: "potential",
              description: analysis.vulnerability.description,
              poc: analysis.vulnerability.poc,
              affectedUrl: target,
              cvssScore: analysis.vulnerability.cvssScore,
              remediation: analysis.vulnerability.remediation
            });
          }
          
          const nextCommandMatch = analysis.nextSteps.match(/```(?:bash|sh)?\n([\s\S]*?)```/);
          const nextCommandExtracted = nextCommandMatch ? nextCommandMatch[1].trim() : "";
          
          aiResponse = `## Análise do Output\n\n${analysis.nextSteps}${nextCommandExtracted ? "\n\n### Próximo Comando\n\n\`\`\`bash\n" + nextCommandExtracted + "\n\`\`\`" : ""}`;
        } else {
          // É descrição inicial ou pergunta, gerar comando
          let scope: { inScope: string[], outOfScope: string[] } = { inScope: [target], outOfScope: [] };
          if (session.programId) {
            const program = await db.getProgramById(session.programId);
            if (program) {
              scope = program.scope as { inScope: string[], outOfScope: string[] };
            }
          }
          const attackVectorsTested = (session.attackVectors as string[]) || [];
          
          const result = await analyzeTargetAndGenerateCommand(
            target,
            scope,
            history.map(h => ({ role: h.role as "user" | "assistant", content: h.content })),
            attackVectorsTested
          );
          
          if (!attackVectorsTested.includes(result.attackVector)) {
            await db.updateSessionAttackVectors(sessionId, [...attackVectorsTested, result.attackVector]);
          }
          
          aiResponse = `${result.explanation}\n\n### Comando Sugerido\n\n\`\`\`bash\n${result.command}\n\`\`\`\n\n**Vetor de Ataque**: ${result.attackVector}\n\nExecute este comando no seu Kali Linux e cole o output completo aqui para eu analisar.`;
        }
        
        // Salvar resposta da IA
        await db.createChatMessage({
          sessionId,
          role: "assistant",
          content: aiResponse,
          messageType: "chat"
        });
        
        return { success: true };
      }),

    generateCommand: protectedProcedure
      .input(z.object({
        sessionId: z.number(),
        target: z.string(),
        scope: z.object({
          inScope: z.array(z.string()),
          outOfScope: z.array(z.string())
        })
      }))
      .mutation(async ({ input }) => {
        const history = await db.getChatMessagesBySessionId(input.sessionId);
        const conversationHistory = history.map(msg => ({
          role: msg.role,
          content: msg.content
        }));

        const session = await db.getSessionById(input.sessionId);
        const attackVectorsTested = (session?.attackVectors as string[]) || [];

        const result = await analyzeTargetAndGenerateCommand(
          input.target,
          input.scope,
          conversationHistory,
          attackVectorsTested
        );

        await db.createChatMessage({
          sessionId: input.sessionId,
          role: "assistant",
          content: result.command,
          messageType: "command"
        });

        if (!attackVectorsTested.includes(result.attackVector)) {
          await db.updateSessionAttackVectors(input.sessionId, [...attackVectorsTested, result.attackVector]);
        }

        return result;
      }),

    submitOutput: protectedProcedure
      .input(z.object({
        sessionId: z.number(),
        command: z.string(),
        output: z.string(),
        target: z.string()
      }))
      .mutation(async ({ ctx, input }) => {
        await db.createChatMessage({
          sessionId: input.sessionId,
          role: "user",
          content: input.output,
          messageType: "output"
        });

        const analysis = await analyzeCommandOutput(
          input.command,
          input.output,
          input.target
        );

        if (analysis.vulnerabilityDetected && analysis.vulnerability) {
          const session = await db.getSessionById(input.sessionId);
          await db.createVulnerability({
            sessionId: input.sessionId,
            programId: session?.programId,
            userId: ctx.user.id,
            title: `${analysis.vulnerability.type} encontrado`,
            type: analysis.vulnerability.type,
            severity: analysis.vulnerability.severity,
            status: "potential",
            description: analysis.vulnerability.description,
            poc: analysis.vulnerability.poc,
            affectedUrl: input.target,
            cvssScore: analysis.vulnerability.cvssScore,
            remediation: analysis.vulnerability.remediation
          });
        }

        await db.createChatMessage({
          sessionId: input.sessionId,
          role: "assistant",
          content: analysis.nextSteps,
          messageType: "analysis",
          metadata: { 
            vulnerabilityDetected: analysis.vulnerabilityDetected,
            severity: analysis.vulnerability?.severity
          }
        });

        return analysis;
      }),

    getHistory: protectedProcedure
      .input(z.object({ sessionId: z.number() }))
      .query(async ({ input }) => {
        return await db.getChatMessagesBySessionId(input.sessionId);
      })
  }),

  // Vulnerabilities
  vulnerabilities: router({
    list: protectedProcedure.query(async ({ ctx }) => {
      return await db.getVulnerabilitiesByUserId(ctx.user.id);
    }),

    bySession: protectedProcedure
      .input(z.object({ sessionId: z.number() }))
      .query(async ({ input }) => {
        return await db.getVulnerabilitiesBySessionId(input.sessionId);
      }),

    updateStatus: protectedProcedure
      .input(z.object({
        id: z.number(),
        status: z.enum(["confirmed", "potential", "false_positive"])
      }))
      .mutation(async ({ input }) => {
        await db.updateVulnerabilityStatus(input.id, input.status);
        return { success: true };
      })
  }),

  // Reports
  reports: router({
    generate: protectedProcedure
      .input(z.object({
        sessionId: z.number(),
        title: z.string()
      }))
      .mutation(async ({ ctx, input }) => {
        const session = await db.getSessionById(input.sessionId);
        if (!session) throw new Error("Session not found");

        const vulnerabilities = await db.getVulnerabilitiesBySessionId(input.sessionId);
        
        const reportContent = await generateVulnerabilityReport(
          session.title,
          vulnerabilities.map(v => ({
            title: v.title,
            type: v.type,
            severity: v.severity,
            description: v.description,
            poc: v.poc || "",
            affectedUrl: v.affectedUrl || "",
            remediation: v.remediation || "",
            cvssScore: v.cvssScore || undefined
          })),
          session.target
        );

        await db.createReport({
          sessionId: input.sessionId,
          userId: ctx.user.id,
          title: input.title,
          content: reportContent,
          format: "markdown"
        });

        return { success: true, content: reportContent };
      }),

    list: protectedProcedure.query(async ({ ctx }) => {
      return await db.getReportsByUserId(ctx.user.id);
    }),

    bySession: protectedProcedure
      .input(z.object({ sessionId: z.number() }))
      .query(async ({ input }) => {
        return await db.getReportsBySessionId(input.sessionId);
      })
  }),
});

export type AppRouter = typeof appRouter;
