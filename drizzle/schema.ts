import { int, mysqlEnum, mysqlTable, text, timestamp, varchar, boolean, json } from "drizzle-orm/mysql-core";

/**
 * Core user table backing auth flow.
 */
export const users = mysqlTable("users", {
  id: int("id").autoincrement().primaryKey(),
  openId: varchar("openId", { length: 64 }).notNull().unique(),
  name: text("name"),
  email: varchar("email", { length: 320 }),
  loginMethod: varchar("loginMethod", { length: 64 }),
  role: mysqlEnum("role", ["user", "admin"]).default("user").notNull(),
  createdAt: timestamp("createdAt").defaultNow().notNull(),
  updatedAt: timestamp("updatedAt").defaultNow().onUpdateNow().notNull(),
  lastSignedIn: timestamp("lastSignedIn").defaultNow().notNull(),
});

export type User = typeof users.$inferSelect;
export type InsertUser = typeof users.$inferInsert;

/**
 * Bug bounty programs/targets
 */
export const programs = mysqlTable("programs", {
  id: int("id").autoincrement().primaryKey(),
  userId: int("userId").notNull(),
  name: varchar("name", { length: 255 }).notNull(),
  description: text("description"),
  scope: json("scope").$type<{ inScope: string[]; outOfScope: string[] }>().notNull(),
  platform: varchar("platform", { length: 100 }), // HackerOne, Bugcrowd, etc.
  url: text("url"),
  createdAt: timestamp("createdAt").defaultNow().notNull(),
  updatedAt: timestamp("updatedAt").defaultNow().onUpdateNow().notNull(),
});

export type Program = typeof programs.$inferSelect;
export type InsertProgram = typeof programs.$inferInsert;

/**
 * Hunting sessions - each session represents one bug hunting attempt
 */
export const sessions = mysqlTable("sessions", {
  id: int("id").autoincrement().primaryKey(),
  userId: int("userId").notNull(),
  programId: int("programId"),
  title: varchar("title", { length: 255 }).notNull(),
  target: text("target").notNull(), // URL or IP being tested
  status: mysqlEnum("status", ["active", "paused", "completed", "archived"]).default("active").notNull(),
  attackVectors: json("attackVectors").$type<string[]>(), // Tested attack vectors
  createdAt: timestamp("createdAt").defaultNow().notNull(),
  updatedAt: timestamp("updatedAt").defaultNow().onUpdateNow().notNull(),
});

export type Session = typeof sessions.$inferSelect;
export type InsertSession = typeof sessions.$inferInsert;

/**
 * Chat messages - commands and outputs
 */
export const chatMessages = mysqlTable("chatMessages", {
  id: int("id").autoincrement().primaryKey(),
  sessionId: int("sessionId").notNull(),
  role: mysqlEnum("role", ["user", "assistant", "system"]).notNull(),
  content: text("content").notNull(),
  messageType: mysqlEnum("messageType", ["command", "output", "analysis", "description", "chat"]).notNull(),
  metadata: json("metadata").$type<{ 
    commandExecuted?: boolean;
    vulnerabilityDetected?: boolean;
    severity?: string;
  }>(),
  createdAt: timestamp("createdAt").defaultNow().notNull(),
});

export type ChatMessage = typeof chatMessages.$inferSelect;
export type InsertChatMessage = typeof chatMessages.$inferInsert;

/**
 * Vulnerabilities found during hunting
 */
export const vulnerabilities = mysqlTable("vulnerabilities", {
  id: int("id").autoincrement().primaryKey(),
  sessionId: int("sessionId").notNull(),
  programId: int("programId"),
  userId: int("userId").notNull(),
  title: varchar("title", { length: 255 }).notNull(),
  type: varchar("type", { length: 100 }).notNull(), // SQL Injection, XSS, CSRF, etc.
  severity: mysqlEnum("severity", ["critical", "high", "medium", "low", "info"]).notNull(),
  status: mysqlEnum("status", ["confirmed", "potential", "false_positive"]).default("potential").notNull(),
  description: text("description").notNull(),
  poc: text("poc"), // Proof of concept
  affectedUrl: text("affectedUrl"),
  cvssScore: varchar("cvssScore", { length: 10 }),
  remediation: text("remediation"),
  discoveredAt: timestamp("discoveredAt").defaultNow().notNull(),
  updatedAt: timestamp("updatedAt").defaultNow().onUpdateNow().notNull(),
});

export type Vulnerability = typeof vulnerabilities.$inferSelect;
export type InsertVulnerability = typeof vulnerabilities.$inferInsert;

/**
 * Generated reports
 */
export const reports = mysqlTable("reports", {
  id: int("id").autoincrement().primaryKey(),
  sessionId: int("sessionId"),
  vulnerabilityId: int("vulnerabilityId"),
  userId: int("userId").notNull(),
  title: varchar("title", { length: 255 }).notNull(),
  content: text("content").notNull(), // Markdown format
  format: mysqlEnum("format", ["markdown", "pdf", "json"]).default("markdown").notNull(),
  fileUrl: text("fileUrl"), // S3 URL if exported
  createdAt: timestamp("createdAt").defaultNow().notNull(),
});

export type Report = typeof reports.$inferSelect;
export type InsertReport = typeof reports.$inferInsert;
