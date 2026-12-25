import { formatCurrency, formatPercent, formatSignedCurrency } from "@/lib/format";
import type { CapTraderState } from "@/lib/state";

// Hero card gradient is literal blue (paper) / red (live), not bg-accent —
// the gradient IS the mode signal, and the accent palette is reserved for
// brand-mark accents elsewhere. P&L tones (text-emerald-200 / text-red-200)
// stay literal so they read with enough contrast against the colored gradient.
const PAPER_GRADIENT = "from-blue-600 to-blue-700 dark:from-blue-700 dark:to-blue-800";
const LIVE_GRADIENT = "from-red-600 to-red-700 dark:from-red-700 dark:to-red-800";

export function EquityRow({ state }: { state: CapTraderState }) {
  const { equity, last_equity, cash } = state.account;
  const todayDelta = equity - last_equity;
  const todayPct = last_equity > 0 ? todayDelta / last_equity : 0;
  const invested = Math.max(0, equity - cash);
  const investedLabel = invested > 0 ? formatCurrency(invested) : "$0.00 (flat)";
  const gradient = state.mode === "live" ? LIVE_GRADIENT : PAPER_GRADIENT;
  // -100 hits WCAG AA (~5:1) on both gradients; -200 only cleared AA-large.
  const todayTone = todayDelta >= 0 ? "text-emerald-100" : "text-red-100";

  return (
    <section
      className={`rounded-xl bg-gradient-to-r ${gradient} p-5 text-white shadow-lg sm:p-6 lg:p-7`}
    >
      <div className="text-xs font-semibold uppercase tracking-wider text-white/70">Equity</div>
      <div className="cursor-blink mt-2 text-3xl font-bold leading-tight tracking-tight sm:text-4xl lg:text-5xl">
        {formatCurrency(equity)}
      </div>
      {/* Mobile (<sm): stack to single column so 7-figure values don't squeeze
          the Today cell into truncation. sm+: 3-col with vertical dividers. */}
      <div className="mt-5 flex flex-col gap-3 border-t border-white/15 pt-4 sm:grid sm:grid-cols-3 sm:divide-x sm:divide-white/15 sm:gap-0">
        <Stat
          label="Today"
          value={`${formatSignedCurrency(todayDelta)} ${formatPercent(todayPct)}`}
          valueClass={todayTone}
        />
        <Stat label="Cash" value={formatCurrency(cash)} className="sm:pl-4" />
        <Stat label="Invested" value={investedLabel} className="sm:pl-4" />
      </div>
    </section>
  );
}

function Stat({
  label,
  value,
  valueClass = "",
  className = "",
}: {
  label: string;
  value: string;
  valueClass?: string;
  className?: string;
}) {
  return (
    <div className={`flex min-w-0 flex-col ${className}`}>
      <span className="text-xs font-medium uppercase tracking-wider text-white/70">{label}</span>
      <span className={`mt-1 truncate text-sm font-semibold sm:text-base ${valueClass}`}>{value}</span>
    </div>
  );
}
