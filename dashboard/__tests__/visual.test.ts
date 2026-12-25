import { describe, expect, it } from "vitest";
import { bucketOf, groupByBucket } from "@/components/ChList";
import { healthPill } from "@/components/StatusLastRow";
import { STALE_THRESHOLD_MS } from "@/lib/state";
import type { CapTraderState, ChEntry } from "@/lib/state";

// Minimal state fixture — only the fields healthPill reads.
function makeState(overrides: Partial<CapTraderState> = {}): CapTraderState {
  return {
    schema_version: 1,
    pushed_at: new Date(Date.now() - 60_000).toISOString(),
    pushed_by: "test",
    reason: "cycle_end",
    mode: "paper",
    phase: "test",
    config_hash: "h",
    tests: { passed: 0, total: 0 },
    service: { status: "active", pid: 1, restarts: 0, started_at: null, uptime_seconds: 0 },
    account: { equity: 0, last_equity: 0, cash: 0, buying_power: 0, currency: "USD" },
    positions: [],
    open_orders: [],
    recent_fills: [],
    gate_a: { passed: true, missing: [] },
    gate_b: { passed: true, completed: 1, required: 1 },
    scans: { times: [], next_run: null },
    ch: [],
    equity_history: [],
    ...overrides,
  } as CapTraderState;
}

// CH-021: brackets dropped from labels, `cls` (Tailwind classes) replaced by
// semantic `tone` (PillTone) so the Pill component picks the color scheme.
describe("healthPill (A9)", () => {
  it("returns OK / positive when active and fresh", () => {
    const pill = healthPill(makeState());
    expect(pill.label).toBe("OK");
    expect(pill.tone).toBe("positive");
  });

  it("returns STALE / warning when active but push is past threshold", () => {
    const oldPush = new Date(Date.now() - STALE_THRESHOLD_MS - 60_000).toISOString();
    const pill = healthPill(makeState({ pushed_at: oldPush }));
    expect(pill.label).toBe("STALE");
    expect(pill.tone).toBe("warning");
  });

  it("returns HALT / negative when service is not active", () => {
    const pill = healthPill(
      makeState({ service: { status: "halted", pid: null, restarts: 0, started_at: null, uptime_seconds: 0 } }),
    );
    expect(pill.label).toBe("HALT");
    expect(pill.tone).toBe("negative");
  });

  it("returns STALE when pushed_at is unparseable", () => {
    const pill = healthPill(makeState({ pushed_at: "not-a-date" }));
    expect(pill.label).toBe("STALE");
  });
});

describe("bucketOf (A11)", () => {
  it("classifies confirmed/shipped as CONFIRMED", () => {
    expect(bucketOf("confirmed")).toBe("CONFIRMED");
    expect(bucketOf("shipped 2026-06-05")).toBe("CONFIRMED");
  });

  it("classifies rejected as REJECTED", () => {
    expect(bucketOf("rejected by reviewer")).toBe("REJECTED");
  });

  it("classifies open/active/observation as OPEN", () => {
    expect(bucketOf("open")).toBe("OPEN");
    expect(bucketOf("active observation")).toBe("OPEN");
    expect(bucketOf("under observation")).toBe("OPEN");
  });

  it("falls back to OTHER for unknown status", () => {
    expect(bucketOf("?")).toBe("OTHER");
    expect(bucketOf("unknown")).toBe("OTHER");
  });
});

describe("groupByBucket (A11)", () => {
  function ch(id: string, status: string): ChEntry {
    return { id, title: `${id} title`, status, date: null };
  }

  it("groups entries by their classified bucket", () => {
    const groups = groupByBucket([
      ch("CH-001", "open"),
      ch("CH-002", "confirmed"),
      ch("CH-003", "rejected"),
      ch("CH-004", "open"),
    ]);
    expect(groups.get("OPEN")?.map((c) => c.id)).toEqual(["CH-001", "CH-004"]);
    expect(groups.get("CONFIRMED")?.map((c) => c.id)).toEqual(["CH-002"]);
    expect(groups.get("REJECTED")?.map((c) => c.id)).toEqual(["CH-003"]);
    expect(groups.has("OTHER")).toBe(false);
  });

  it("returns an empty map for an empty input", () => {
    expect(groupByBucket([]).size).toBe(0);
  });
});
