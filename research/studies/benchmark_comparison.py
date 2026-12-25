"""CapTrader paper account vs SPY buy-and-hold (VISION Phase-2 secondary metric).

Produces every figure in `docs/BENCHMARK_COMPARISON.md`.

**Why this is a study and not a feature.** `S10.2` (SPY comparison) is deferred
to Phase 3 in STORY_MAP and stays deferred: nothing here runs in the pipeline,
nothing is scheduled, and `core/` is untouched. This is a one-off measurement
filed as evidence alongside the operator's acceptance of CH-032 `stop`.

**Design note — the endpoint the answer is sensitive to.** The account closed
both MRVL legs on 2026-06-04 and sat in cash; SPY then fell 2.58% on 06-05. A
benchmark entering at the 06-04 close eats that drop, one entering at the 06-05
close does not, and the gap between the two readings is 2.7 percentage points.
Both are reported. The date-aligned comparison (identical days on both legs) is
the 06-05 entry; the 06-04 entry is the reading more favourable to CapTrader,
and it is favourable because the account happened to be flat, not because it
made a call. Reporting only the favourable one would be the error this file
exists to prevent.

Read-only throughout: `captrader.db` is opened `mode=ro` and Alpaca is used for
market data only. Requires an Alpaca key; needs no trading permission.

Run:  venv/bin/python -m research.studies.benchmark_comparison
"""

import os
import sqlite3
import statistics
from datetime import datetime
from pathlib import Path

from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from dotenv import load_dotenv

REPO = Path(__file__).resolve().parent.parent.parent
DB = REPO / "captrader.db"

BENCHMARK = "SPY"
TRADING_DAYS_PER_YEAR = 252

# The first trade opened 2026-05-19; the account's starting equity was $100,000.
FIRST_TRADE_DATE = "2026-05-19"
STARTING_EQUITY = 100_000.00

# Bars must be split/dividend adjusted. SIGNAL_STUDY found that unadjusted bars
# read a split as a return, which silently corrupts every downstream figure.
ADJUSTMENT = Adjustment.ALL

# The paper/basic Alpaca data plan is IEX-only; SIP is denied (CH-001).
FEED = DataFeed.IEX


def _equity_curve() -> list[tuple[str, float]]:
    """Daily equity snapshots, oldest first. Read-only."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        return list(con.execute("SELECT date, equity FROM equity_snapshots ORDER BY date"))
    finally:
        con.close()


def _closed_cycles() -> list[tuple[str, str, float]]:
    """Every completed buy->exit cycle: (ticker, closed_at, realized_pnl)."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    try:
        return list(con.execute(
            "SELECT ticker, closed_at, realized_pnl FROM trades "
            "WHERE realized_pnl IS NOT NULL ORDER BY id"
        ))
    finally:
        con.close()


def _benchmark_closes(start: datetime, end: datetime) -> dict[str, float]:
    """SPY daily closes keyed by ISO date."""
    load_dotenv(REPO / ".env")
    client = StockHistoricalDataClient(
        os.getenv("ALPACA_API_KEY"), os.getenv("ALPACA_SECRET_KEY")
    )
    bars = client.get_stock_bars(StockBarsRequest(
        symbol_or_symbols=[BENCHMARK],
        timeframe=TimeFrame.Day,
        start=start,
        end=end,
        adjustment=ADJUSTMENT,
        feed=FEED,
    )).data[BENCHMARK]
    return {str(b.timestamp.date()): b.close for b in bars}


def _max_drawdown(series: list[float]) -> float:
    peak, worst = float("-inf"), 0.0
    for v in series:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1)
    return worst


def _annualized_vol(levels: list[float]) -> float:
    rets = [levels[i] / levels[i - 1] - 1 for i in range(1, len(levels))]
    return statistics.pstdev(rets) * (TRADING_DAYS_PER_YEAR ** 0.5)


def main() -> None:
    equity = _equity_curve()
    closes = _benchmark_closes(datetime(2026, 5, 15), datetime(2026, 9, 3))

    first_snap, last_snap = equity[0][0], equity[-1][0]
    final_equity = equity[-1][1]

    # ---- full life: first trade -> today -----------------------------------
    print("=" * 72)
    print(f"FULL LIFE  {FIRST_TRADE_DATE} -> {last_snap}")
    print("=" * 72)
    spy_first = closes[FIRST_TRADE_DATE]
    spy_last = closes[last_snap]
    cap_ret = final_equity / STARTING_EQUITY - 1
    spy_ret = spy_last / spy_first - 1
    print(f"  CapTrader  {STARTING_EQUITY:>12,.2f} -> {final_equity:>12,.2f}   {100*cap_ret:>7.2f}%")
    print(f"  {BENCHMARK}        {spy_first:>12,.2f} -> {spy_last:>12,.2f}   {100*spy_ret:>7.2f}%")
    print(f"  difference                                    {100*(cap_ret-spy_ret):>7.2f} pp")

    # ---- realized book, and how much of it is one event --------------------
    cycles = _closed_cycles()
    total = sum(p for _, _, p in cycles)
    mrvl = sum(p for t, _, p in cycles if t == "MRVL")
    print("\n  Realized book")
    for ticker, closed_at, pnl in cycles:
        print(f"    {ticker:<6} closed {closed_at[:10]}  {pnl:>12,.2f}")
    print(f"    {'TOTAL':<6} {len(cycles)} cycles          {total:>12,.2f}")
    print(f"    {'MRVL':<6} only                 {mrvl:>12,.2f}")
    print(f"    {'ex-MRVL':<6}                    {total - mrvl:>12,.2f}")
    print(f"    check: {STARTING_EQUITY:,.2f} + {total:,.2f} = {STARTING_EQUITY+total:,.2f} "
          f"vs equity {final_equity:,.2f} -> unrealized {final_equity-STARTING_EQUITY-total:,.2f}")

    # ---- post-MRVL: the window with the catalyst removed --------------------
    print("\n" + "=" * 72)
    print(f"POST-MRVL  {first_snap} -> {last_snap}")
    print("=" * 72)

    aligned = [(d, e, closes[d]) for d, e in equity if d in closes]
    cap_levels = [e for _, e, _ in aligned]
    spy_levels = [s for _, _, s in aligned]
    cap_ret = cap_levels[-1] / cap_levels[0] - 1

    print(f"  aligned trading days: {len(aligned)}")
    print(f"  CapTrader  {cap_levels[0]:>12,.2f} -> {cap_levels[-1]:>12,.2f}   {100*cap_ret:>7.2f}%")

    # Both defensible benchmark entries. The day before the first snapshot is
    # the day the account went to cash; the first snapshot is the date-aligned
    # entry. Report the range, never just the flattering end.
    prior = sorted(d for d in closes if d < first_snap)[-1]
    print(f"\n  {BENCHMARK} entry sensitivity (the account was flat across this boundary):")
    for label, entry_date in (("day of exit", prior), ("date-aligned", first_snap)):
        entry = closes[entry_date]
        b_ret = spy_levels[-1] / entry - 1
        print(f"    {label:<13} {entry_date}  {entry:>8,.2f} -> {spy_levels[-1]:>8,.2f}   "
              f"{100*b_ret:>6.2f}%   difference {100*(cap_ret-b_ret):>6.2f} pp")
    print(f"    {BENCHMARK} moved {100*(closes[first_snap]/closes[prior]-1):.2f}% "
          f"on {first_snap}; that single day is the whole sensitivity.")

    # ---- risk characteristics ----------------------------------------------
    flat = sum(
        1 for i in range(1, len(cap_levels))
        if abs(cap_levels[i] / cap_levels[i - 1] - 1) < 1e-9
    )
    print("\n  Risk characteristics")
    print(f"    {'':<22}{'CapTrader':>12}{BENCHMARK:>12}")
    print(f"    {'annualized vol':<22}{100*_annualized_vol(cap_levels):>11.2f}%"
          f"{100*_annualized_vol(spy_levels):>11.2f}%")
    print(f"    {'max drawdown':<22}{100*_max_drawdown(cap_levels):>11.2f}%"
          f"{100*_max_drawdown(spy_levels):>11.2f}%")
    print(f"    {'flat days':<22}{flat:>11}/{len(cap_levels)-1}{0:>11}")
    print("\n    Lower vol with a negative return is worse on every risk-adjusted")
    print("    measure, not better; most of it is the flat days spent in cash.")


if __name__ == "__main__":
    main()
