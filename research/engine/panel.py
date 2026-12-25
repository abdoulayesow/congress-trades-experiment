"""Point-in-time panel and feature computation (S13.1).

The `as_of` slice is enforced here, at the panel layer, and nowhere else.
Call sites cannot opt out. That is deliberate: the live system computes every
filter against `datetime.now()` (`data/market.py:101,167`), which is exactly
why it cannot measure its own selector, and pushing the slice down to call
sites would reproduce the same defect one layer lower.

Features reuse the bot's own pure functions — `calculate_indicators` and the
`check_*` family in `strategy/technical.py` — so the harness measures the
strategy that ships rather than a reimplementation of it.
"""

import pandas as pd

from core.config import TechnicalConfig
from strategy.technical import calculate_indicators

# Enough history for SMA-50 plus a margin for holidays and thin names.
_MIN_BARS = 60

# A 21-day excess return beyond +/-100% is a corporate-action artifact, not
# alpha. No implementable strategy captures a delisted shell's reverse split.
_MAX_PLAUSIBLE_EXCESS = 1.0


def sessions(bars, benchmark="SPY"):
    """Trading calendar, taken from the benchmark's own bars."""
    return sorted(bars.loc[bars.symbol == benchmark, "date"].unique())


def _by_symbol(bars):
    return {sym: g.sort_values("date").reset_index(drop=True)
            for sym, g in bars.groupby("symbol", sort=False)}


def build(bars_split, bars_total, as_of_dates, horizons, config=None,
          benchmark="SPY"):
    """One row per (as_of, symbol) with point-in-time features and forward returns.

    `bars_split` feeds indicators; `bars_total` feeds returns. Forward returns
    are measured **open-to-open from the NEXT session**, never from the
    as_of close: the live bot enters at `close.iloc[-1]` of an in-progress bar
    (`core/pipeline.py:444`), and a study that copies that manufactures edge
    which no tradeable implementation could capture.
    """
    config = config or TechnicalConfig()
    split_by, total_by = _by_symbol(bars_split), _by_symbol(bars_total)
    cal = sessions(bars_total, benchmark)
    pos = {d: i for i, d in enumerate(cal)}
    max_h = max(horizons)

    rows, failures, dropped = [], {}, [0]
    for as_of in as_of_dates:
        i = pos.get(as_of)
        if i is None or i + 1 + max_h >= len(cal):
            continue
        entry_date = cal[i + 1]            # act on the next session, not this close

        bench = total_by.get(benchmark)
        if bench is None:
            continue
        bench_px = bench.set_index("date")["open"]
        if entry_date not in bench_px.index:
            continue

        for sym, sdf in split_by.items():
            if sym == benchmark:
                continue

            hist = sdf[sdf.date <= as_of]           # <-- the only as_of slice
            if len(hist) < _MIN_BARS:
                continue
            try:
                snap = calculate_indicators(hist, sym, config)
            except Exception as e:
                # Counted, not swallowed. An earlier draft used a bare
                # `continue` here and a wrong call signature silently produced
                # an empty panel that looked like a legitimate null result.
                failures[type(e).__name__] = failures.get(type(e).__name__, 0) + 1
                continue
            if snap.sma_50 is None or snap.sma_10 is None or snap.sma_30 is None:
                continue

            tdf = total_by.get(sym)
            if tdf is None:
                continue
            tpx = tdf.set_index("date")["open"]
            if entry_date not in tpx.index:
                continue
            p0 = float(tpx.loc[entry_date])
            b0 = float(bench_px.loc[entry_date])
            if p0 <= 0 or b0 <= 0:
                continue

            row = {
                "as_of": as_of, "symbol": sym,
                # The bot's own trend rule, as shipped.
                "trend_ok": bool(snap.current_price > snap.sma_50
                                 and snap.sma_10 > snap.sma_30),
                "mom_score": snap.current_price / snap.sma_50 - 1.0,
                "rsi": snap.rsi_14,
                "rsi_ok": (snap.rsi_14 is not None
                           and config.rsi_lower <= snap.rsi_14 <= config.rsi_upper),
            }
            for h in horizons:
                ed = cal[i + 1 + h]
                if ed in tpx.index and ed in bench_px.index:
                    r = float(tpx.loc[ed]) / p0 - 1.0
                    b = float(bench_px.loc[ed]) / b0 - 1.0
                    x = r - b
                    # Tradeable-universe screen. A survivorship-safe universe
                    # necessarily includes delisted husks, and their "returns"
                    # are unadjusted reverse-split artifacts rather than price
                    # moves — SPRB printed +228,894% excess at 21 days, on a
                    # momentum score of 0.00. Left in, 149 rows out of 46,574
                    # (0.32%) moved the 21-day mean from -0.93% to +11.04% and
                    # the MDE to 406%.
                    #
                    # Screened at the panel layer, not in the study, so no
                    # study can forget to do it. Rank statistics are immune by
                    # construction; mean-based ones are not, which is the
                    # argument for reporting both.
                    if abs(x) <= _MAX_PLAUSIBLE_EXCESS:
                        row[f"x{h}"] = x
                    else:
                        dropped[0] += 1
            rows.append(row)

    if failures:
        print(f"  indicator failures by type: {failures}", file=__import__("sys").stderr)
    if dropped[0]:
        print(f"  dropped {dropped[0]} implausible returns (|excess| > "
              f"{100*_MAX_PLAUSIBLE_EXCESS:.0f}%) — corporate-action artifacts",
              file=__import__("sys").stderr)
    return pd.DataFrame(rows)
