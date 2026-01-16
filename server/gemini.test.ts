import { describe, expect, it } from "vitest";
import { GoogleGenerativeAI } from "@google/generative-ai";

describe("Gemini API Integration", () => {
  it("should successfully connect to Gemini API with provided key", async () => {
    const apiKey = process.env.GEMINI_API_KEY;
    
    expect(apiKey).toBeDefined();
    expect(apiKey).not.toBe("");
    
    const genAI = new GoogleGenerativeAI(apiKey!);
    const model = genAI.getGenerativeModel({ model: "gemini-1.5-flash" });
    
    // Test with a simple prompt
    const result = await model.generateContent("Say 'API key is valid' if you can read this.");
    const response = result.response.text();
    
    expect(response).toBeDefined();
    expect(response.length).toBeGreaterThan(0);
    expect(response.toLowerCase()).toContain("valid");
  }, 30000); // 30 second timeout for API call
});
