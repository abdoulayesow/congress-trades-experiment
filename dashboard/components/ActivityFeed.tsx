import { Card } from "./Card";
import { CardHeader } from "./CardHeader";
import { EmptyState } from "./EmptyState";
import { Icon } from "./Icon";
import { formatCurrency, formatEtDateTime, formatSignedCurrency, signColor } from "@/lib/format";
import { filterByRange, type Range } from "@/lib/range";
import type { CapTraderState, RecentFill } from "@/lib/state";

function ActivityIcon() {
  return (
    <Icon>
      <path d="M3 12h4l3-8 4 16 3-8h4" />
    </Icon>
  );
}

function FillRow({ fill }: { fill: RecentFill }) {
  const pnl = fill.realized_pnl;
  const isClose = fill.status === "closed";
  const price = fill.close_price ?? fill.fill_price;
  const priceLabel = price !== null ? formatCurrency(price) : "—";
  const whenIso = fill.closed_at ?? fill.opened_at ?? fill.created_at;
  const pnlLabel = pnl !== null ? formatSignedCurrency(pnl) : "—";
  return (
    <div className="row-divide py-2.5">
      <div className="grid grid-cols-[8ch_1fr_auto] items-center gap-2 text-sm sm:hidden">
        <span className="text-strong font-semibold">{fill.ticker}</span>
        <span className="text-body">
          {priceLabel} <span className="text-muted">·</span>{" "}
          <span className={signColor(pnl)}>{pnlLabel}</span>
        </span>
        <span className="text-xs text-muted">{formatEtDateTime(whenIso)}</span>
      </div>
      <div className="hidden grid-cols-[1fr_8ch_6ch_4ch_8ch_8ch] items-center gap-3 text-sm sm:grid">
        <span className="text-muted">{formatEtDateTime(whenIso)}</span>
        <span className="text-strong font-semibold">{fill.ticker}</span>
        <span className="text-muted">{isClose ? "exit" : "entry"}</span>
        <span className="text-muted">{fill.quantity}</span>
        <span className="text-body">{priceLabel}</span>
        <span className={`text-right font-semibold ${signColor(pnl)}`}>{pnlLabel}</span>
      </div>
    </div>
  );
}

export function ActivityFeed({ state, range }: { state: CapTraderState; range: Range }) {
  const filtered = filterByRange(
    state.recent_fills,
    (f) => f.closed_at ?? f.opened_at ?? f.created_at,
    range,
  );
  const meta =
    filtered.length > 0 ? `${filtered.length} fills · ${range}d` : `No fills in last ${range}d`;
  return (
    <Card>
      <CardHeader title="Activity" meta={meta} />
      {filtered.length === 0 ? (
        <EmptyState icon={<ActivityIcon />}>
          No fills in the last {range} days.
        </EmptyState>
      ) : (
        <div className="flex flex-col">
          {filtered.map((f) => (
            <FillRow key={f.id} fill={f} />
          ))}
        </div>
      )}
    </Card>
  );
}
