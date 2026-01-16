import { eq, desc, and } from "drizzle-orm";
import { drizzle } from "drizzle-orm/mysql2";
import { 
  InsertUser, users,
  programs, InsertProgram,
  sessions, InsertSession,
  chatMessages, InsertChatMessage,
  vulnerabilities, InsertVulnerability,
  reports, InsertReport
} from "../drizzle/schema";
import { ENV } from './_core/env';

let _db: ReturnType<typeof drizzle> | null = null;

// Lazily create the drizzle instance so local tooling can run without a DB.
export async function getDb() {
  if (!_db && process.env.DATABASE_URL) {
    try {
      _db = drizzle(process.env.DATABASE_URL);
    } catch (error) {
      console.warn("[Database] Failed to connect:", error);
      _db = null;
    }
  }
  return _db;
}

export async function upsertUser(user: InsertUser): Promise<void> {
  if (!user.openId) {
    throw new Error("User openId is required for upsert");
  }

  const db = await getDb();
  if (!db) {
    console.warn("[Database] Cannot upsert user: database not available");
    return;
  }

  try {
    const values: InsertUser = {
      openId: user.openId,
    };
    const updateSet: Record<string, unknown> = {};

    const textFields = ["name", "email", "loginMethod"] as const;
    type TextField = (typeof textFields)[number];

    const assignNullable = (field: TextField) => {
      const value = user[field];
      if (value === undefined) return;
      const normalized = value ?? null;
      values[field] = normalized;
      updateSet[field] = normalized;
    };

    textFields.forEach(assignNullable);

    if (user.lastSignedIn !== undefined) {
      values.lastSignedIn = user.lastSignedIn;
      updateSet.lastSignedIn = user.lastSignedIn;
    }
    if (user.role !== undefined) {
      values.role = user.role;
      updateSet.role = user.role;
    } else if (user.openId === ENV.ownerOpenId) {
      values.role = 'admin';
      updateSet.role = 'admin';
    }

    if (!values.lastSignedIn) {
      values.lastSignedIn = new Date();
    }

    if (Object.keys(updateSet).length === 0) {
      updateSet.lastSignedIn = new Date();
    }

    await db.insert(users).values(values).onDuplicateKeyUpdate({
      set: updateSet,
    });
  } catch (error) {
    console.error("[Database] Failed to upsert user:", error);
    throw error;
  }
}

export async function getUserByOpenId(openId: string) {
  const db = await getDb();
  if (!db) {
    console.warn("[Database] Cannot get user: database not available");
    return undefined;
  }

  const result = await db.select().from(users).where(eq(users.openId, openId)).limit(1);

  return result.length > 0 ? result[0] : undefined;
}

// Programs
export async function createProgram(program: InsertProgram) {
  const db = await getDb();
  if (!db) throw new Error("Database not available");
  
  const result = await db.insert(programs).values(program);
  return result;
}

export async function getProgramsByUserId(userId: number) {
  const db = await getDb();
  if (!db) return [];
  
  return await db.select().from(programs).where(eq(programs.userId, userId)).orderBy(desc(programs.createdAt));
}

export async function getProgramById(id: number) {
  const db = await getDb();
  if (!db) return undefined;
  
  const result = await db.select().from(programs).where(eq(programs.id, id)).limit(1);
  return result.length > 0 ? result[0] : undefined;
}

// Sessions
export async function createSession(session: InsertSession) {
  const db = await getDb();
  if (!db) throw new Error("Database not available");
  
  const result = await db.insert(sessions).values(session);
  return result;
}

export async function getSessionsByUserId(userId: number) {
  const db = await getDb();
  if (!db) return [];
  
  return await db.select().from(sessions).where(eq(sessions.userId, userId)).orderBy(desc(sessions.createdAt));
}

export async function getSessionById(id: number) {
  const db = await getDb();
  if (!db) return undefined;
  
  const result = await db.select().from(sessions).where(eq(sessions.id, id)).limit(1);
  return result.length > 0 ? result[0] : undefined;
}

export async function updateSessionStatus(id: number, status: "active" | "paused" | "completed" | "archived") {
  const db = await getDb();
  if (!db) throw new Error("Database not available");
  
  await db.update(sessions).set({ status }).where(eq(sessions.id, id));
}

export async function updateSessionAttackVectors(id: number, attackVectors: string[]) {
  const db = await getDb();
  if (!db) throw new Error("Database not available");
  
  await db.update(sessions).set({ attackVectors }).where(eq(sessions.id, id));
}

// Chat Messages
export async function createChatMessage(message: InsertChatMessage) {
  const db = await getDb();
  if (!db) throw new Error("Database not available");
  
  const result = await db.insert(chatMessages).values(message);
  return result;
}

export async function getChatMessagesBySessionId(sessionId: number) {
  const db = await getDb();
  if (!db) return [];
  
  return await db.select().from(chatMessages).where(eq(chatMessages.sessionId, sessionId)).orderBy(chatMessages.createdAt);
}

// Vulnerabilities
export async function createVulnerability(vulnerability: InsertVulnerability) {
  const db = await getDb();
  if (!db) throw new Error("Database not available");
  
  const result = await db.insert(vulnerabilities).values(vulnerability);
  return result;
}

export async function getVulnerabilitiesBySessionId(sessionId: number) {
  const db = await getDb();
  if (!db) return [];
  
  return await db.select().from(vulnerabilities).where(eq(vulnerabilities.sessionId, sessionId)).orderBy(desc(vulnerabilities.discoveredAt));
}

export async function getVulnerabilitiesByUserId(userId: number) {
  const db = await getDb();
  if (!db) return [];
  
  return await db.select().from(vulnerabilities).where(eq(vulnerabilities.userId, userId)).orderBy(desc(vulnerabilities.discoveredAt));
}

export async function updateVulnerabilityStatus(id: number, status: "confirmed" | "potential" | "false_positive") {
  const db = await getDb();
  if (!db) throw new Error("Database not available");
  
  await db.update(vulnerabilities).set({ status }).where(eq(vulnerabilities.id, id));
}

// Reports
export async function createReport(report: InsertReport) {
  const db = await getDb();
  if (!db) throw new Error("Database not available");
  
  const result = await db.insert(reports).values(report);
  return result;
}

export async function getReportsByUserId(userId: number) {
  const db = await getDb();
  if (!db) return [];
  
  return await db.select().from(reports).where(eq(reports.userId, userId)).orderBy(desc(reports.createdAt));
}

export async function getReportsBySessionId(sessionId: number) {
  const db = await getDb();
  if (!db) return [];
  
  return await db.select().from(reports).where(eq(reports.sessionId, sessionId)).orderBy(desc(reports.createdAt));
}
