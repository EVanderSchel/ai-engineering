import { describe, expect, it } from "vitest";
import { normalizeQuery } from "./index.js";

describe("normalizeQuery", () => {
  it("trims and collapses whitespace", () => {
    expect(normalizeQuery("  path \n\t params  ")).toBe("path params");
  });

  it("leaves a clean query unchanged", () => {
    expect(normalizeQuery("dependency injection")).toBe("dependency injection");
  });
});