import { Card } from "./Card";
import { CardHeader } from "./CardHeader";
import { EmptyState } from "./EmptyState";
import { Icon } from "./Icon";
import { formatCurrency, formatSignedCurrency, signColor } from "@/lib/format";
import type { CapTraderState, Position } from "@/lib/state";

function ScanningIcon() {
  return (
    <Icon>
      <circle cx="12" cy="12" r="9" />
      <circle cx="12" cy="12" r="4" />
      <path d="M12 3v2M12 19v2M3 12h2M19 12h2" />
    </Icon>
  );
}

function PositionLine({ p }: { p: Position }) {
  return (
    <div className="row-divide py-2.5 text-sm">
      {/* Mobile (<sm): ticker · price → · pnl. Quantity hidden (always shown
          in StatusDetail anyway). sm+: full 4-col grid with qty + entry. */}
      <div className="grid grid-cols-[8ch_1fr_8ch] items-center gap-2 sm:hidden">
        <span className="text-strong font-semibold">{p.ticker}</span>
        <span className="text-strong truncate font-semibold">
          {formatCurrency(p.current_price)}
        </span>
        <span className={`text-right font-semibold ${signColor(p.unrealized_pnl)}`}>
          {formatSignedCurrency(p.unrealized_pnl)}
        </span>
      </div>
      <div className="hidden grid-cols-[8ch_6ch_1fr_8ch] items-center gap-3 sm:grid">
        <span className="text-strong font-semibold">{p.ticker}</span>
        <span className="text-muted">{p.qty}</span>
        <span className="text-body truncate">
          {formatCurrency(p.entry_price)}{" "}
          <span className="text-muted">→</span>{" "}
          <span className="text-strong font-semibold">{formatCurrency(p.current_price)}</span>
        </span>
        <span className={`text-right font-semibold ${signColor(p.unrealized_pnl)}`}>
          {formatSignedCurrency(p.unrealized_pnl)}
        </span>
      </div>
    </div>
  );
}

export function PositionsRow({ state }: { state: CapTraderState }) {
  const positions = state.positions;
  const meta = positions.length > 0 ? `${positions.length} open` : "Flat — scanning";
  return (
    <Card>
      <CardHeader title="Positions" meta={meta} />
      {positions.length === 0 ? (
        <EmptyState icon={<ScanningIcon />}>
          No open positions. Bot is scanning for setups.
        </EmptyState>
      ) : (
        <div className="flex flex-col">
          {positions.map((p) => (
            <PositionLine key={p.ticker} p={p} />
          ))}
        </div>
      )}
    </Card>
  );
}
