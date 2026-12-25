import { cache } from "react";
import { z } from "zod";
import { kv, STATE_KEY } from "@/lib/kv";

export const SCHEMA_VERSION = 1;

// Stale threshold: 2 hours. The bot pushes on cycle_end (~2x/day) plus startup,
// so anything older than ~4h is genuinely concerning.
export const STALE_THRESHOLD_MS = 2 * 60 * 60 * 1000;

// ---------------------------------------------------------------------------
// Zod schemas — must mirror scripts/push_state.py::build_state(). Bump
// SCHEMA_VERSION on any breaking change; /api/state rejects mismatches.
// ---------------------------------------------------------------------------

export const PositionSchema = z.object({
  ticker: z.string(),
  qty: z.number(),
  market_value: z.number(),
  entry_price: z.number(),
  current_price: z.number(),
  unrealized_pnl: z.number(),
});

export const OpenOrderSchema = z.object({
  id: z.string(),
  ticker: z.string(),
  side: z.string(),
  type: z.string(),
  qty: z.number().nullable(),
  submitted_at: z.string().nullable(),
});

export const RecentFillSchema = z.object({
  id: z.number(),
  ticker: z.string(),
  side: z.string(),
  quantity: z.number(),
  fill_price: z.number().nullable(),
  close_price: z.number().nullable(),
  realized_pnl: z.number().nullable(),
  status: z.string(),
  opened_at: z.string().nullable(),
  closed_at: z.string().nullable(),
  created_at: z.string(),
});

export const ChEntrySchema = z.object({
  id: z.string(),
  title: z.string(),
  status: z.string(),
  date: z.string().nullable(),
});

export const EquityPointSchema = z.object({
  date: z.string(),
  equity: z.number(),
});

export const CapTraderStateSchema = z.object({
  schema_version: z.literal(SCHEMA_VERSION),
  pushed_at: z.string(),
  pushed_by: z.string(),
  reason: z.enum(["startup", "cycle_end", "shutting-down"]),
  mode: z.enum(["paper", "live"]),
  phase: z.string(),
  config_hash: z.string(),
  tests: z.object({
    passed: z.number(),
    total: z.number(),
  }),
  service: z.object({
    status: z.string(),
    pid: z.number().nullable(),
    restarts: z.number(),
    started_at: z.string().nullable(),
    uptime_seconds: z.number().nullable(),
  }),
  account: z.object({
    equity: z.number(),
    last_equity: z.number(),
    cash: z.number(),
    buying_power: z.number(),
    currency: z.string(),
  }),
  positions: z.array(PositionSchema),
  open_orders: z.array(OpenOrderSchema),
  recent_fills: z.array(RecentFillSchema),
  gate_a: z.object({
    passed: z.boolean(),
    missing: z.array(z.string()),
  }),
  gate_b: z.object({
    passed: z.boolean(),
    completed: z.number(),
    required: z.number(),
  }),
  scans: z.object({
    times: z.array(z.string()),
    next_run: z.string().nullable(),
  }),
  ch: z.array(ChEntrySchema),
  equity_history: z.array(EquityPointSchema),
});

export type CapTraderState = z.infer<typeof CapTraderStateSchema>;
export type Position = z.infer<typeof PositionSchema>;
export type RecentFill = z.infer<typeof RecentFillSchema>;
export type ChEntry = z.infer<typeof ChEntrySchema>;
export type EquityPoint = z.infer<typeof EquityPointSchema>;

// ---------------------------------------------------------------------------
// KV access
// ---------------------------------------------------------------------------

// React.cache memoizes per-request, collapsing the layout + page reads into a
// single KV round-trip. Critical for free-tier KV budget — see CH-020 risks.
// Returns null on any failure (connection, parse, schema mismatch) — callers
// render the StaleBanner / waiting state.
export const readState = cache(
  async (): Promise<CapTraderState | null> => {
    try {
      const raw = await kv.get(STATE_KEY);
      if (!raw) return null;
      const parsed = CapTraderStateSchema.safeParse(raw);
      if (parsed.success) return parsed.data;
      // Surface schema drift in Vercel logs — silent null would mask a Python
      // build_state() change that ships ahead of the TypeScript schema.
      console.error("readState: schema validation failed", parsed.error.flatten());
      return null;
    } catch (err) {
      console.error("readState: KV read failed", err);
      return null;
    }
  },
);

export function isStale(state: CapTraderState | null, thresholdMs = STALE_THRESHOLD_MS): boolean {
  if (!state) return true;
  const pushedAt = Date.parse(state.pushed_at);
  if (Number.isNaN(pushedAt)) return true;
  return Date.now() - pushedAt > thresholdMs;
}
