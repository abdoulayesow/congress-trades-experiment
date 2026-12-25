import { describe, expect, it } from "vitest";
import { CapTraderStateSchema, SCHEMA_VERSION, isStale } from "@/lib/state";

const validSample = {
  schema_version: SCHEMA_VERSION,
  pushed_at: "2026-06-05T18:00:00.000Z",
  pushed_by: "captrader-omen",
  reason: "cycle_end",
  mode: "paper",
  phase: "Phase 1-extended · Gate B cleared",
  config_hash: "6a44f4aa185a93df",
  tests: { passed: 7, total: 8 },
  service: {
    status: "active",
    pid: 1234,
    restarts: 0,
    started_at: "2026-06-01T19:35:00.000Z",
    uptime_seconds: 400_000,
  },
  account: {
    equity: 117_340.85,
    last_equity: 115_233.35,
    cash: 117_340.85,
    buying_power: 234_681.7,
    currency: "USD",
  },
  positions: [],
  open_orders: [],
  recent_fills: [],
  gate_a: { passed: true, missing: [] },
  gate_b: { passed: true, completed: 2, required: 1 },
  scans: { times: ["09:35", "13:00"], next_run: "2026-06-06T13:35:00.000Z" },
  ch: [],
  equity_history: [{ date: "2026-06-04", equity: 117_340.85 }],
};

describe("CapTraderStateSchema", () => {
  it("accepts a well-formed sample", () => {
    const parsed = CapTraderStateSchema.safeParse(validSample);
    expect(parsed.success).toBe(true);
  });

  it("rejects mismatched schema_version", () => {
    const bad = { ...validSample, schema_version: 99 };
    expect(CapTraderStateSchema.safeParse(bad).success).toBe(false);
  });

  it("rejects unknown mode", () => {
    const bad = { ...validSample, mode: "shadow" };
    expect(CapTraderStateSchema.safeParse(bad).success).toBe(false);
  });

  it("rejects missing account field", () => {
    const { account: _account, ...rest } = validSample;
    void _account;
    expect(CapTraderStateSchema.safeParse(rest).success).toBe(false);
  });
});

describe("isStale", () => {
  it("treats null state as stale", () => {
    expect(isStale(null)).toBe(true);
  });

  it("is not stale for a fresh push (now-ish)", () => {
    const fresh = {
      ...validSample,
      pushed_at: new Date(Date.now() - 60_000).toISOString(),
    };
    expect(isStale(CapTraderStateSchema.parse(fresh))).toBe(false);
  });

  it("is stale beyond threshold", () => {
    const longAgo = {
      ...validSample,
      pushed_at: new Date(Date.now() - 24 * 60 * 60 * 1000).toISOString(),
    };
    expect(isStale(CapTraderStateSchema.parse(longAgo))).toBe(true);
  });
});
