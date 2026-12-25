"""Is the control arm's +0.88%/15d a PERIOD effect or a UNIVERSE effect?

`trend_conditional.py`'s control arm — the 527 congress-favoured names on
dates with no disclosure — reports a trend spread of roughly +0.9%/15d over
2025-07 to 2026-07. SELECTOR_STUDY reports ~-0.2% over 711 survivorship-safe
names and 123 non-overlapping rebalances across 10.2 years. The CH-032
Reviewer ranked resolving that disagreement AHEAD of any standard-error
refinement, because if the +0.9% is a property of the *universe* rather than
the *period*, then SELECTOR_STUDY's universe choice is the defect and the
exhibit underpinning the `stop` verdict has no support.

The two hypotheses make opposite predictions, and one run separates them:

  PERIOD    the same 527 names over 2016-2024 show ~no spread; the 2025-26
            window is a momentum regime. SELECTOR_STUDY stands.
  UNIVERSE  the same 527 names show ~+0.9% in 2016-2024 too; the trend rule
            works on large liquid names and SELECTOR_STUDY's survivorship-safe
            stride sample is what buried it. The `stop` exhibit collapses.

Design differences from `trend_conditional.py`, both deliberate:

- **Non-overlapping monthly rebalances**, SELECTOR_STUDY's `REBALANCE_EVERY`
  convention. Disclosure dates arrive ~7/month and their forward windows
  overlap almost completely; calendar rebalances spaced >= the horizon do not.
  This removes the overlap defect rather than correcting for it.
- **No congress arm.** Congressional coverage begins 2025-06; this study runs
  where there are no disclosures at all, which is the point.
"""

import os
import sys
from datetime import date

from alpaca.data.enums import Adjustment
from dotenv import load_dotenv

from research.data import bars as bars_mod
from research.engine import panel as panel_mod
from research.engine import stats
from research.studies.trend_conditional import purchase_events

# Pinned, not date.today(). `bars.fetch` keys its cache on `label` alone, so a
# moving end date silently pins the cache to whichever day it first ran.
_START = date(2015, 6, 1)          # warmup for a 2016-01 first rebalance
_END = date(2025, 5, 31)           # ends BEFORE the congress window opens
_HORIZONS = [5, 10, 15, 21]
_TRADED = 15
_REBALANCE_EVERY = 21              # sessions; >= max horizon => non-overlapping


def main():
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "..", "..", ".env"))

    tickers = sorted({t for t, _, _ in purchase_events()})
    syms = tickers + ["SPY"]
    print(f"Universe: the {len(tickers)} congress-purchased tickers, measured "
          f"{_START} -> {_END} (before any disclosure in our data)",
          file=sys.stderr)

    b_split = bars_mod.fetch(syms, _START, _END, Adjustment.SPLIT,
                             label="era_split")
    b_total = bars_mod.fetch(syms, _START, _END, Adjustment.ALL,
                             label="era_total")

    cal = panel_mod.sessions(b_total)
    as_ofs = cal[::_REBALANCE_EVERY]
    print(f"  {len(cal):,} sessions -> {len(as_ofs)} non-overlapping "
          f"rebalances every {_REBALANCE_EVERY}", file=sys.stderr)

    df = panel_mod.build(b_split, b_total, as_ofs, _HORIZONS)
    rows = df.to_dict("records")
    analysed = sorted({r["as_of"] for r in rows})
    print(f"  panel rows: {len(rows):,}   as_of analysed: {len(analysed)} "
          f"({analysed[0]} -> {analysed[-1]})", file=sys.stderr)

    print(f"\nNon-overlapping monthly rebalances, clustered on rebalance date.")
    print(f"Comparison targets: SELECTOR_STUDY ~-0.16%/-0.21% at 15d/21d; "
          f"trend_conditional control arm +0.88%/15d (2025-26).\n")

    for h in _HORIZONS:
        col, star = f"x{h}", "   <-- TRADED HORIZON" if h == _TRADED else ""
        ok = [(r[col], r["as_of"]) for r in rows
              if r.get("trend_ok") and r.get(col) is not None and r[col] == r[col]]
        no = [(r[col], r["as_of"]) for r in rows
              if not r.get("trend_ok") and r.get(col) is not None and r[col] == r[col]]

        # Paired by rebalance: one difference per cluster, so no single date
        # can dominate through row count. This is the estimator the CH-032
        # Reviewer showed was robust when Armstrong's 303-row cluster entered.
        byo, byn = {}, {}
        for v, c in ok:
            byo.setdefault(c, []).append(v)
        for v, c in no:
            byn.setdefault(c, []).append(v)
        shared = sorted(set(byo) & set(byn))
        diffs = [sum(byo[c]) / len(byo[c]) - sum(byn[c]) / len(byn[c])
                 for c in shared]
        sp = stats.summarise(diffs, shared, "SPREAD (paired)")
        r_ok = stats.summarise([v for v, _ in ok], [c for _, c in ok], "trend PASS")
        r_no = stats.summarise([v for v, _ in no], [c for _, c in no], "trend FAIL")

        print(f"=== {h}-session excess vs SPY ==={star}")
        for r in (r_ok, r_no, sp):
            t = "  n/a" if r["t"] != r["t"] else f"{r['t']:>5.2f}"
            print(f"    {r['label']:<18} n={r['n']:>6}  cl={r['clusters']:>4}  "
                  f"mean={100*r['mean']:>7.3f}%  se={100*r['se']:>6.3f}%  "
                  f"t={t}  MDE={100*r['mde']:>5.2f}%")


if __name__ == "__main__":
    main()
