"""Does the technical layer predict forward returns, independent of Congress?

This is the one hypothesis the CH-031 T3 panel found had never been measured
with power, in either direction. `docs/SIGNAL_STUDY.md` answered the raw
congressional signal (powered null at 5 days). It says nothing about the
selector, because the selector was never applied to a sample large enough to
measure — 54 of 61 BUYs traced to a single disclosure, giving 7 clusters.

Here the technical layer is measured standalone, on a broad universe,
clustered by rebalance date. Read-only: no writes to captrader.db, no imports
from core.pipeline or execution.

Run from the repo root:  venv/bin/python -m research.studies.trend_ic
"""

import os
import sys

import pandas as pd
from dotenv import load_dotenv

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, REPO)
load_dotenv(os.path.join(REPO, ".env"))

from alpaca.data.enums import Adjustment                      # noqa: E402
from research.data import bars as bars_mod                    # noqa: E402
from research.engine import panel as panel_mod                # noqa: E402
from research.engine.stats import (                           # noqa: E402
    MIN_CLUSTERS, mde, spearman_ic, summarise,
)

HORIZONS = [5, 10, 15, 21]
BENCH = "SPY"
START = pd.Timestamp("2016-01-01", tz="UTC")
END = pd.Timestamp("2026-08-01", tz="UTC")
REBALANCE_EVERY = 21          # non-overlapping ~monthly, so windows don't overlap


def _fmt(r):
    t = "     n/a" if pd.isna(r["t"]) else f"{r['t']:>8.2f}"
    return (f"{r['label']:<26} n={r['n']:>6}  cl={r['clusters']:>3}  "
            f"mean={100*r['mean']:>+6.2f}%  MDE={100*r['mde']:>5.2f}%  "
            f"hit={100*r['hit_rate']:>5.1f}%  t={t}")


def main(universe_limit=1600):
    print("Universe: active + delisted US equities (survivorship-safe)", file=sys.stderr)
    syms = bars_mod.survivorship_safe_universe()
    # Over-sample deliberately: many delisted names return no bars in the
    # window, so a 400-symbol sample yielded only 174 usable series. 1600
    # yields ~711, enough for a ~369-symbol median cross-section.
    print(f"  {len(syms):,} total; sampling {universe_limit}", file=sys.stderr)
    # Deterministic sample — no RNG, so the study is reproducible.
    sample = sorted(syms)[::max(1, len(syms) // universe_limit)][:universe_limit]
    if BENCH not in sample:
        sample.append(BENCH)

    print("Fetching SPLIT-adjusted bars (indicators)...", file=sys.stderr)
    b_split = bars_mod.fetch(sample, START, END, Adjustment.SPLIT, label="split")
    print("Fetching ALL-adjusted bars (returns)...", file=sys.stderr)
    b_total = bars_mod.fetch(sample, START, END, Adjustment.ALL, label="total")

    cal = panel_mod.sessions(b_total, BENCH)
    as_ofs = cal[::REBALANCE_EVERY]
    print(f"Calendar {cal[0]} .. {cal[-1]}  ({len(cal)} sessions, "
          f"{len(as_ofs)} rebalances)", file=sys.stderr)

    df = panel_mod.build(b_split, b_total, as_ofs, HORIZONS, benchmark=BENCH)
    print(f"Panel: {len(df):,} (as_of, symbol) rows\n", file=sys.stderr)
    if df.empty:
        print("EMPTY PANEL — nothing to report."); return

    print("=" * 96)
    print("A. THE BOT'S TREND RULE, STANDALONE  (price>SMA50 AND SMA10>SMA30)")
    print("   excess vs SPY, entry at the NEXT session's open. Clustered by rebalance date.")
    print("=" * 96)
    for h in HORIZONS:
        col = f"x{h}"
        sub = df[["as_of", "trend_ok", col]].dropna()
        if len(sub) < 50:
            continue
        yes = sub[sub.trend_ok]
        no = sub[~sub.trend_ok]
        for name, s in (("trend PASS", yes), ("trend FAIL", no)):
            if len(s) >= 50:
                print(f"  h={h:>2}  " + _fmt(summarise(list(s[col]), list(s.as_of), name)))
        if len(yes) >= 50 and len(no) >= 50:
            print(f"  h={h:>2}  {'SPREAD (pass-fail)':<26} "
                  f"{100*(yes[col].mean()-no[col].mean()):>+6.2f}%")
        print()

    print("=" * 96)
    print("B. DOES THE RSI 35-65 BAND ADD OR SUBTRACT?")
    print("=" * 96)
    for h in HORIZONS:
        col = f"x{h}"
        sub = df[["as_of", "trend_ok", "rsi_ok", col]].dropna()
        if len(sub) < 50:
            continue
        t_only = sub[sub.trend_ok]
        t_and_r = sub[sub.trend_ok & sub.rsi_ok]
        for name, s in (("trend only", t_only), ("trend AND rsi", t_and_r)):
            if len(s) >= 50:
                print(f"  h={h:>2}  " + _fmt(summarise(list(s[col]), list(s.as_of), name)))
        print()

    print("=" * 96)
    print("C. CROSS-SECTIONAL RANK IC of the momentum score (price/SMA50 - 1)")
    print("   Per rebalance date, then averaged. This is the number the Sharpe floor")
    print("   translates into — the Architect's bar is ~0.045-0.061 gross.")
    print("=" * 96)
    for h in HORIZONS:
        col = f"x{h}"
        ics, dates = [], []
        for d, g in df.dropna(subset=[col]).groupby("as_of"):
            if len(g) >= 30:
                ic = spearman_ic(list(g.mom_score), list(g[col]))
                if pd.notna(ic):
                    ics.append(ic); dates.append(d)
        if len(ics) >= 3:
            r = summarise(ics, dates, f"IC h={h}")
            t = "n/a" if pd.isna(r["t"]) else f"{r['t']:.2f}"
            print(f"  h={h:>2}  dates={len(ics):>3}  mean IC={r['mean']:>+.4f}  "
                  f"MDE={r['mde']:>.4f}  t={t}"
                  f"{'   [t suppressed: <%d clusters]' % MIN_CLUSTERS if pd.isna(r['t']) else ''}")

    print()
    print("=" * 96)
    print("HOW TO READ THIS")
    print("=" * 96)
    print("  A point estimate above the bar with an MDE larger than the effect is NOT")
    print("  a finding — it is an underpowered design. Compare mean to MDE first, and")
    print("  only then look at t. t is suppressed below "
          f"{MIN_CLUSTERS} clusters by design.")
    df.to_csv(os.path.join(REPO, "research", "studies", "trend_panel.csv"), index=False)


if __name__ == "__main__":
    main()
