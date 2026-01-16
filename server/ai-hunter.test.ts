import { describe, expect, it } from "vitest";
import { analyzeTargetAndGenerateCommand, analyzeCommandOutput } from "./ai-hunter";

describe("AI Hunter Integration", () => {
  it("should generate a reconnaissance command for new target", async () => {
    const result = await analyzeTargetAndGenerateCommand(
      "example.com",
      { inScope: ["*.example.com"], outOfScope: ["admin.example.com"] },
      [],
      []
    );

    expect(result).toBeDefined();
    expect(result.command).toBeDefined();
    expect(typeof result.command).toBe("string");
    expect(result.command.length).toBeGreaterThan(0);
    expect(result.explanation).toBeDefined();
    expect(result.attackVector).toBeDefined();
    
    // Should start with reconnaissance
    expect(result.command.toLowerCase()).toMatch(/nmap|dig|whois|host|ping|assetfinder|subfinder|amass/);
  }, 30000);

  it("should analyze command output and detect patterns", async () => {
    const mockOutput = `
Starting Nmap scan on example.com
PORT     STATE SERVICE
80/tcp   open  http
443/tcp  open  https
22/tcp   open  ssh
3306/tcp open  mysql
    `;

    const result = await analyzeCommandOutput(
      "nmap -sV example.com",
      mockOutput,
      "example.com"
    );

    expect(result).toBeDefined();
    expect(result.vulnerabilityDetected).toBeDefined();
    expect(typeof result.vulnerabilityDetected).toBe("boolean");
    expect(result.nextSteps).toBeDefined();
    expect(typeof result.nextSteps).toBe("string");
  }, 30000);

  it("should generate progressive commands based on history", async () => {
    const history = [
      { role: "assistant", content: "nmap -sV example.com" },
      { role: "user", content: "PORT 80/tcp open http" }
    ];

    const result = await analyzeTargetAndGenerateCommand(
      "example.com",
      { inScope: ["*.example.com"], outOfScope: [] },
      history,
      ["reconnaissance"]
    );

    expect(result).toBeDefined();
    expect(result.command).toBeDefined();
    // Should progress beyond reconnaissance
    expect(result.attackVector).not.toBe("reconnaissance");
  }, 30000);
});
