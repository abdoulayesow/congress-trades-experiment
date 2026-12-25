import { Card } from "./Card";
import { Pill, type PillTone } from "./Pill";
import { formatCurrency, formatRelative, formatSignedCurrency } from "@/lib/format";
import { isStale, type CapTraderState, type RecentFill } from "@/lib/state";

function describeLastEvent(fill: RecentFill | undefined, now: number): string {
  if (!fill) return "No recent fills";
  const direction = fill.status === "closed" ? "close" : "fill";
  const price = fill.close_price ?? fill.fill_price;
  const when = formatRelative(fill.closed_at ?? fill.opened_at ?? fill.created_at, now);
  const priceLabel = price !== null ? ` @ ${formatCurrency(price)}` : "";
  const pnlLabel = fill.realized_pnl !== null ? ` · ${formatSignedCurrency(fill.realized_pnl)}` : "";
  return `${fill.ticker} ${direction}${priceLabel}${pnlLabel} · ${when}`;
}

function gateLabel(state: CapTraderState): string {
  const a = state.gate_a.passed ? "A:PASS" : "A:FAIL";
  const b = state.gate_b.passed
    ? `B:PASS ${state.gate_b.completed}/${state.gate_b.required}`
    : `B:WAIT ${state.gate_b.completed}/${state.gate_b.required}`;
  return `${a} · ${b}`;
}

// Amber STALE pill when service is active but the last push is past threshold
// — a degraded push pipeline against a still-running bot is a different
// runbook than a halt.
export function healthPill(state: CapTraderState): { label: string; tone: PillTone } {
  if (state.service.status !== "active") return { label: "HALT", tone: "negative" };
  if (isStale(state)) return { label: "STALE", tone: "warning" };
  return { label: "OK", tone: "positive" };
}

function StatCell({
  label,
  children,
  className = "",
}: {
  label: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <div className={className}>
      <div className="label-muted">{label}</div>
      <div className="text-body mt-1 text-sm">{children}</div>
    </div>
  );
}

export function StatusLastRow({ state, now }: { state: CapTraderState; now: number }) {
  const lastFill = state.recent_fills[0];
  const pill = healthPill(state);
  return (
    <Card>
      <div className="divide-card grid grid-cols-1 divide-y sm:grid-cols-3 sm:divide-x sm:divide-y-0">
        <StatCell label="Service" className="pb-3 sm:pb-0 sm:pr-4">
          <div className="flex items-center gap-2">
            <span className="sr-only">Service status:</span>
            <Pill tone={pill.tone} role="status">
              {pill.label}
            </Pill>
            <span>
              {state.service.status} · {state.service.restarts} restarts
            </span>
          </div>
        </StatCell>
        <StatCell label="Gates" className="py-3 sm:px-4 sm:py-0">
          {gateLabel(state)}
        </StatCell>
        <StatCell label="Last event" className="pt-3 sm:pl-4 sm:pt-0">
          <span className="block truncate">{describeLastEvent(lastFill, now)}</span>
        </StatCell>
      </div>
    </Card>
  );
}
