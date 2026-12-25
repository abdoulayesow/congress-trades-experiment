import { describe, expect, it } from "vitest";
import { DEFAULT_RANGE, filterByRange, parseRange } from "@/lib/range";

describe("parseRange", () => {
  it("returns default for undefined", () => {
    expect(parseRange(undefined)).toBe(DEFAULT_RANGE);
  });

  it("parses 7d, 30d, 90d", () => {
    expect(parseRange("7d")).toBe(7);
    expect(parseRange("30d")).toBe(30);
    expect(parseRange("90d")).toBe(90);
  });

  it("parses bare numbers", () => {
    expect(parseRange("30")).toBe(30);
  });

  it("clamps disallowed values to default", () => {
    expect(parseRange("14d")).toBe(DEFAULT_RANGE);
    expect(parseRange("365d")).toBe(DEFAULT_RANGE);
    expect(parseRange("garbage")).toBe(DEFAULT_RANGE);
  });

  it("uses the first entry of an array (URLSearchParams shape)", () => {
    expect(parseRange(["7d", "90d"])).toBe(7);
  });
});

describe("filterByRange", () => {
  const now = Date.parse("2026-06-05T18:00:00Z");
  const items = [
    { ts: "2026-06-05T17:00:00Z" }, // 1h ago
    { ts: "2026-06-01T18:00:00Z" }, // 4d ago
    { ts: "2026-05-30T18:00:00Z" }, // 6d ago
    { ts: "2026-04-30T18:00:00Z" }, // 36d ago
  ];

  it("returns only items within the last 7 days", () => {
    const result = filterByRange(items, (i) => i.ts, 7, now);
    expect(result).toHaveLength(3);
  });

  it("returns more items at 30d", () => {
    const result = filterByRange(items, (i) => i.ts, 30, now);
    expect(result).toHaveLength(3);
  });

  it("returns all items at 90d", () => {
    const result = filterByRange(items, (i) => i.ts, 90, now);
    expect(result).toHaveLength(4);
  });

  it("ignores items with null timestamp", () => {
    const dirty = [...items, { ts: null }];
    const result = filterByRange(dirty as { ts: string | null }[], (i) => i.ts, 90, now);
    expect(result).toHaveLength(4);
  });
});
