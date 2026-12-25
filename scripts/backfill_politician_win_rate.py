"""One-shot backfill of politicians.win_rate from historical Quiver disclosures (CH-022).

For each politician with Purchase signals in the last N days, computes:
    win_rate = fraction of purchases where stock excess return over SPY is positive
               (measured from transaction_date to min(transaction_date + 365d, today))

Default behavior is DRY-RUN — prints proposed writes without touching the DB.
Pass --commit to land the writes. Idempotent: re-runs overwrite the row's stats
and stamp seeded_from with a fresh run-date suffix.

Invocation:
    venv/bin/python -m scripts.backfill_politician_win_rate              # dry-run
    venv/bin/python -m scripts.backfill_politician_win_rate --commit     # writes
    venv/bin/python -m scripts.backfill_politician_win_rate --commit --lookback-days 730

Precondition for CH-022 ship (see docs/CHANGE_HYPOTHESIS.md). Not invoked on the
scheduler — operator runs by hand.
"""

import argparse
import logging
import sys
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import Iterable

import pandas as pd

from data.database import get_db
from data.market import fetch_historical_bars

logger = logging.getLogger("captrader.backfill")

# Skip purchases too recent to have meaningful realized return.
MIN_ELAPSED_DAYS = 14
# Cap the evaluation window at 1 year (the "rolling 12-month" in CH-022).
EVAL_WINDOW_DAYS = 365
# Bars to request from market.py — covers the lookback + headroom for early evals.
BARS_FETCH_DAYS = 400
SPY_TICKER = "SPY"


@dataclass
class PoliticianStats:
    name: str
    total_trades_tracked: int
    profitable_trades: int

    @property
    def win_rate(self) -> float:
        if self.total_trades_tracked == 0:
            return 0.0
        return self.profitable_trades / self.total_trades_tracked


def _load_purchase_signals(lookback_days: int) -> list[tuple[str, str, str]]:
    """Return (politician_name, ticker, transaction_date) for in-window purchases."""
    cutoff = (date.today() - timedelta(days=lookback_days)).isoformat()
    with get_db() as conn:
        rows = conn.execute(
            """SELECT politician_name, ticker, transaction_date
                 FROM signals
                WHERE transaction_type = 'Purchase'
                  AND transaction_date IS NOT NULL
                  AND transaction_date >= ?""",
            (cutoff,),
        ).fetchall()
    return [(r["politician_name"], r["ticker"], r["transaction_date"]) for r in rows]


def _price_on_or_after(df: pd.DataFrame, target: date) -> float | None:
    """Return the close price on the first bar at or after `target`, else None."""
    target_ts = pd.Timestamp(target, tz="UTC")
    after = df.index[df.index >= target_ts]
    if len(after) == 0:
        return None
    return float(df.loc[after[0], "close"])


def _price_on_or_before(df: pd.DataFrame, target: date) -> float | None:
    """Return the close price on the last bar at or before `target`, else None."""
    target_ts = pd.Timestamp(target, tz="UTC")
    before = df.index[df.index <= target_ts]
    if len(before) == 0:
        return None
    return float(df.loc[before[-1], "close"])


def _compute_excess_return(
    ticker_df: pd.DataFrame,
    spy_df: pd.DataFrame,
    t_buy: date,
    t_eval: date,
) -> float | None:
    """stock_return - spy_return between t_buy and t_eval. None if data missing."""
    stock_entry = _price_on_or_after(ticker_df, t_buy)
    stock_exit = _price_on_or_before(ticker_df, t_eval)
    spy_entry = _price_on_or_after(spy_df, t_buy)
    spy_exit = _price_on_or_before(spy_df, t_eval)
    if None in (stock_entry, stock_exit, spy_entry, spy_exit):
        return None
    if stock_entry == 0 or spy_entry == 0:
        return None
    stock_return = (stock_exit - stock_entry) / stock_entry
    spy_return = (spy_exit - spy_entry) / spy_entry
    return stock_return - spy_return


def compute_politician_stats(
    purchases: Iterable[tuple[str, str, str]],
    ticker_bars: dict[str, pd.DataFrame],
    spy_df: pd.DataFrame,
    today: date | None = None,
) -> list[PoliticianStats]:
    """Aggregate purchases into one PoliticianStats per politician."""
    today = today or date.today()
    totals: dict[str, int] = defaultdict(int)
    profitable: dict[str, int] = defaultdict(int)

    for politician, ticker, tx_date_str in purchases:
        try:
            t_buy = datetime.strptime(tx_date_str, "%Y-%m-%d").date()
        except ValueError:
            continue
        elapsed = (today - t_buy).days
        if elapsed < MIN_ELAPSED_DAYS:
            continue
        ticker_df = ticker_bars.get(ticker)
        if ticker_df is None or ticker_df.empty:
            continue
        t_eval = min(t_buy + timedelta(days=EVAL_WINDOW_DAYS), today)
        excess = _compute_excess_return(ticker_df, spy_df, t_buy, t_eval)
        if excess is None:
            continue
        totals[politician] += 1
        if excess > 0:
            profitable[politician] += 1

    return [
        PoliticianStats(
            name=name,
            total_trades_tracked=totals[name],
            profitable_trades=profitable[name],
        )
        for name in sorted(totals)
    ]


def _seeded_from_tag(today: date | None = None) -> str:
    return f"backfill_v1_{(today or date.today()).isoformat()}"


def write_stats(stats: list[PoliticianStats], seeded_from: str) -> int:
    """UPSERT politician rows. Returns count written."""
    written = 0
    with get_db() as conn:
        for s in stats:
            conn.execute(
                """INSERT INTO politicians (name, total_trades_tracked, profitable_trades,
                                            win_rate, seeded_from, updated_at)
                   VALUES (?, ?, ?, ?, ?, datetime('now'))
                   ON CONFLICT(name) DO UPDATE SET
                       total_trades_tracked = excluded.total_trades_tracked,
                       profitable_trades    = excluded.profitable_trades,
                       win_rate             = excluded.win_rate,
                       seeded_from          = excluded.seeded_from,
                       updated_at           = datetime('now')""",
                (s.name, s.total_trades_tracked, s.profitable_trades, s.win_rate, seeded_from),
            )
            written += 1
    return written


def _print_stats(stats: list[PoliticianStats], header: str) -> None:
    print(f"\n{header}")
    print(f"{'name':40} {'total':>6} {'profit':>7} {'win_rate':>9}")
    print("-" * 65)
    for s in sorted(stats, key=lambda r: r.total_trades_tracked, reverse=True):
        print(f"{s.name[:40]:40} {s.total_trades_tracked:>6} {s.profitable_trades:>7} {s.win_rate:>9.2%}")
    print(f"\nTotal: {len(stats)} politicians with ≥1 evaluable purchase.")


def main(commit: bool, lookback_days: int) -> int:
    purchases = _load_purchase_signals(lookback_days)
    if not purchases:
        print(f"No Purchase signals in last {lookback_days} days. Nothing to do.")
        return 0

    distinct_tickers = sorted({ticker for _, ticker, _ in purchases})
    logger.info("Fetching bars for %d distinct tickers + SPY", len(distinct_tickers))
    ticker_bars: dict[str, pd.DataFrame] = {}
    for ticker in distinct_tickers:
        df = fetch_historical_bars(ticker, days=BARS_FETCH_DAYS)
        if df is not None and not df.empty:
            ticker_bars[ticker] = df

    spy_df = fetch_historical_bars(SPY_TICKER, days=BARS_FETCH_DAYS)
    if spy_df is None or spy_df.empty:
        print(f"FATAL: could not fetch SPY bars; cannot compute excess returns.")
        return 1

    stats = compute_politician_stats(purchases, ticker_bars, spy_df)
    if not stats:
        print("No politicians had evaluable purchases (all too recent, or missing market data).")
        return 0

    if commit:
        seeded = _seeded_from_tag()
        written = write_stats(stats, seeded)
        _print_stats(stats, f"WROTE {written} politician rows (seeded_from={seeded})")
    else:
        _print_stats(stats, "DRY-RUN — proposed writes (pass --commit to land)")
    return 0


def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument(
        "--commit",
        action="store_true",
        help="Actually write to the politicians table. Default is dry-run.",
    )
    p.add_argument(
        "--lookback-days",
        type=int,
        default=EVAL_WINDOW_DAYS,
        help=f"Days of signal history to consider (default: {EVAL_WINDOW_DAYS}).",
    )
    return p.parse_args()


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    args = _parse_args()
    sys.exit(main(commit=args.commit, lookback_days=args.lookback_days))
