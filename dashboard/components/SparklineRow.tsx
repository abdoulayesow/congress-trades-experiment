"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Card } from "./Card";
import { CardHeader } from "./CardHeader";
import { EmptyState } from "./EmptyState";
import { Icon } from "./Icon";
import { formatCurrency } from "@/lib/format";
import { filterByRange, type Range } from "@/lib/range";
import type { CapTraderState } from "@/lib/state";

// Chart line tracks the mode accent — gold for paper, crimson for live.
// Recharts wants string colors (not CSS vars), so we mirror --brand-gold-500
// and --crimson-500 from globals.css here.
const ACCENT_PAPER = "rgb(212, 175, 55)";
const ACCENT_LIVE = "rgb(220, 38, 38)";
const GRID_LINE = "rgba(148, 163, 184, 0.18)";
const AXIS_LABEL = "rgba(107, 114, 128, 0.85)";

type Point = { date: string; equity: number };

function ChartTooltip({ active, payload, label }: {
  active?: boolean;
  payload?: Array<{ value: number }>;
  label?: string;
}) {
  if (!active || !payload?.length) return null;
  // bg-black/90 literal — tooltip needs guaranteed contrast against any line
  // color in both light and dark themes; deferring to theme tokens would risk
  // an unreadable tooltip in one of the four states.
  return (
    <div
      className="rounded-lg border border-brand-gold-500 bg-black/90 px-3 py-2 text-sm text-white shadow-lg"
      style={{ whiteSpace: "nowrap" }}
    >
      <div className="text-xs uppercase tracking-wider text-white/60">{label}</div>
      <div className="font-semibold tabular-nums">{formatCurrency(payload[0].value)}</div>
    </div>
  );
}

function TrendIcon() {
  return (
    <Icon>
      <path d="M3 17l6-6 4 4 8-8" />
      <path d="M14 7h7v7" />
    </Icon>
  );
}

function summarize(values: number[]) {
  const first = values[0];
  const last = values[values.length - 1];
  let min = first;
  let max = first;
  for (const v of values) {
    if (v < min) min = v;
    if (v > max) max = v;
  }
  // first === 0 makes percent change undefined; surface "n/a" rather than a
  // misleading "+0.0%".
  const hasBase = first !== 0;
  const change = hasBase ? (last - first) / first : 0;
  const pctLabel = hasBase ? `${change >= 0 ? "+" : ""}${(change * 100).toFixed(1)}%` : "n/a";
  return { first, last, min, max, pctLabel };
}

export function SparklineRow({ state, range }: { state: CapTraderState; range: Range }) {
  const points: Point[] = filterByRange(state.equity_history, (p) => p.date, range);
  if (points.length === 0) {
    return (
      <Card>
        <CardHeader title="Equity curve" meta={`${range}d window empty`} />
        <EmptyState icon={<TrendIcon />}>Equity history accumulating.</EmptyState>
      </Card>
    );
  }
  const values = points.map((p) => p.equity);
  const { min, max, last, pctLabel } = summarize(values);
  const stroke = state.mode === "live" ? ACCENT_LIVE : ACCENT_PAPER;
  const srSummary =
    `Equity ranged from ${formatCurrency(min)} to ${formatCurrency(max)}, ` +
    `currently ${formatCurrency(last)}, ${pctLabel} over ${range} days.`;

  return (
    <Card>
      <CardHeader title="Equity curve" meta={`${pctLabel} · ${range}d`} />
      <p className="sr-only">{srSummary}</p>
      <div aria-hidden="true" className="h-60 w-full lg:h-72">
        <ResponsiveContainer>
          <LineChart data={points} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
            <CartesianGrid stroke={GRID_LINE} vertical={false} />
            <XAxis
              dataKey="date"
              tick={{ fill: AXIS_LABEL, fontSize: 11 }}
              tickLine={false}
              axisLine={false}
              minTickGap={32}
            />
            <YAxis
              domain={["dataMin", "dataMax"]}
              tick={{ fill: AXIS_LABEL, fontSize: 11 }}
              tickLine={false}
              axisLine={false}
              tickFormatter={(v) => formatCurrency(v).replace(".00", "")}
              width={72}
            />
            <Tooltip content={<ChartTooltip />} cursor={{ stroke, strokeOpacity: 0.4 }} />
            <Line
              type="monotone"
              dataKey="equity"
              stroke={stroke}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, fill: stroke }}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>
      <div className="mt-2 flex justify-end text-xs text-muted tabular-nums">
        min {formatCurrency(min)} · max {formatCurrency(max)} · last {formatCurrency(last)}
      </div>
    </Card>
  );
}
