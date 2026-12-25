"""The conditional design over the FULL disclosure history (CH-032 follow-on).

The CH-032 Architect's recommendation, verbatim:

    "Run the conditional design over the full Quiver history, not the bot's
    14 months, with non-overlapping windows. The DB holds 14 months only
    because that is what the bot ingested; Quiver has years more. At
    2016-2026 with >=15-session spacing you would get ~120 independent
    windows -- clearing MIN_CLUSTERS with room, spanning multiple momentum
    regimes, and capable of resolving the interaction rather than gesturing
    at it. That is the study that should have existed before Phase 1 ever
    ran... If it returns an interaction with a lower bound above zero at the
    traded horizon, I will change my vote and say so in writing."

`docs/CONDITIONAL_STUDY.md` could not resolve the interaction: 14 months of
bot-ingested disclosures collapse to 13 non-overlapping monthly clusters
against `stats.MIN_CLUSTERS = 20`, and a leave-one-cluster-out jackknife moved
the point estimate by 51% of its own value. The limit was the ingestion
window, not the data.

**Design.** Non-overlapping rebalances every 21 sessions, 2015-2026. At each
rebalance `t`:

  CONGRESS  tickers with a purchase FILED in (t-21, t] -- freshly disclosed,
            and therefore actionable at t by a trader reading the filings
  CONTROL   every other ticker in the same universe at the same t

Both arms are scored with the bot's own shipped trend rule via the audited
panel layer. The estimand is the **difference-in-differences**: does
conditioning on a disclosure change what the trend filter is worth? Clusters
are rebalance dates, non-overlapping by construction, so the overlap defect
that limited the 14-month study is removed rather than corrected for.
"""

import math
import os
import sys
from datetime import date

from alpaca.data.enums import Adjustment
from dotenv import load_dotenv

from research.data import bars as bars_mod
from research.data.congress_history import purchase_events
from research.engine import panel as panel_mod
from research.engine import stats

_START = date(2014, 6, 1)          # warmup ahead of the first 2015 rebalance
_END = date(2026, 8, 14)           # pinned, never date.today()
_HORIZONS = [5, 10, 15, 21]
_TRADED = 15
_REBALANCE_EVERY = 21              # sessions; >= max horizon => non-overlapping
_MIN_EVENTS = 3                    # universe floor, see universe()
_CHUNK = 400                       # symbols per cached fetch slice


def universe(events):
    """Tickers congress bought at least `_MIN_EVENTS` times over the history.

    Deterministic and applied to BOTH arms, so it cannot manufacture an
    interaction. It exists to keep the bar fetch tractable: the floor covers
    94.2% of events with 54% of the symbols. One-off oddities that Alpaca
    would reject one rejected batch at a time are dropped here instead.
    """
    counts = events.ticker.value_counts()
    return sorted(counts[counts >= _MIN_EVENTS].index)


def fetch_chunked(syms, adjustment, tag):
    """Resumable fetch. Each slice caches on completion, so a run killed by a
    timeout resumes where it stopped rather than starting over."""
    import hashlib
    import pandas as pd
    # The label must encode the UNIVERSE, not just the slice index.
    # `bars.fetch` keys its cache on `label` alone, so a label of
    # `full_split_0` would silently reuse a previous run's symbols after
    # `_MIN_EVENTS` changed or the archive refreshed. Third occurrence of
    # this defect class in the harness (bars.py, trend_conditional.py, here)
    # — it belongs in the invariance suite as a harness-level invariant.
    uhash = hashlib.sha256("|".join(syms).encode()).hexdigest()[:8]
    frames = []
    for i in range(0, len(syms), _CHUNK):
        part = syms[i:i + _CHUNK]
        label = f"full_{tag}_{uhash}_{i // _CHUNK}"
        print(f"  slice {i // _CHUNK + 1}/{-(-len(syms) // _CHUNK)} ({tag})",
              file=sys.stderr)
        frames.append(bars_mod.fetch(part, _START, _END, adjustment, label=label))
    return pd.concat(frames, ignore_index=True).drop_duplicates(["symbol", "date"])


def _fmt(r, label=None):
    t = "  n/a" if r["t"] != r["t"] else f"{r['t']:>6.2f}"
    return (f"    {(label or r['label']):<26} n={r['n']:>6}  cl={r['clusters']:>4}  "
            f"mean={100*r['mean']:>7.3f}%  se={100*r['se']:>6.3f}%  "
            f"t={t}  MDE={100*r['mde']:>5.2f}%")


def _paired(rows, horizon):
    """Per-rebalance (PASS mean - FAIL mean). Cluster-weighted: one difference
    per rebalance date, so no single date can dominate through row count --
    the estimator the CH-032 Reviewer showed was robust when a 33%-weight
    cluster entered the 14-month sample."""
    col = f"x{horizon}"
    byo, byn = {}, {}
    for r in rows:
        v = r.get(col)
        if v is None or v != v:
            continue
        (byo if r.get("trend_ok") else byn).setdefault(r["as_of"], []).append(v)
    shared = sorted(set(byo) & set(byn))
    return ([sum(byo[c]) / len(byo[c]) - sum(byn[c]) / len(byn[c]) for c in shared],
            shared)


def main():
    load_dotenv()

    events = purchase_events(min_year=2015)
    syms = universe(events)
    print(f"universe: {len(syms):,} tickers with >= {_MIN_EVENTS} purchases "
          f"({len(events):,} events, {events.filer.nunique()} filers)",
          file=sys.stderr)

    b_split = fetch_chunked(syms + ["SPY"], Adjustment.SPLIT, "split")
    b_total = fetch_chunked(syms + ["SPY"], Adjustment.ALL, "total")

    cal = panel_mod.sessions(b_total)
    as_ofs = cal[::_REBALANCE_EVERY]
    print(f"  {len(cal):,} sessions -> {len(as_ofs)} non-overlapping rebalances",
          file=sys.stderr)

    df = panel_mod.build(b_split, b_total, as_ofs, _HORIZONS)
    rows = df.to_dict("records")
    analysed = sorted({r["as_of"] for r in rows})
    print(f"  panel rows: {len(rows):,}   rebalances analysed: {len(analysed)} "
          f"({analysed[0]} -> {analysed[-1]})", file=sys.stderr)

    # A ticker is CONGRESS at rebalance t if a purchase was FILED in the
    # 21 sessions ending at t -- i.e. disclosed since the previous rebalance,
    # and actionable at t. `Filed`, never `Traded`: the two clocks differ by a
    # median 122 days (CH-024) and only the filing date is observable.
    pos = {d: i for i, d in enumerate(cal)}
    fresh = {}
    for tkr, filed, _traded, _filer in events.itertuples(index=False):
        i = pos.get(filed)
        if i is None:                      # filed on a non-session; roll forward
            later = [d for d in cal if d >= filed]
            if not later:
                continue
            i = pos[later[0]]
        for t in analysed:
            j = pos[t]
            if j - _REBALANCE_EVERY < i <= j:
                fresh.setdefault(t, set()).add(tkr)

    congress = [r for r in rows if r["symbol"] in fresh.get(r["as_of"], ())]
    control = [r for r in rows if r["symbol"] not in fresh.get(r["as_of"], ())]
    covered = sum(1 for t in analysed if fresh.get(t))
    print(f"  congress {len(congress):,} rows / control {len(control):,} rows; "
          f"{covered}/{len(analysed)} rebalances have >=1 fresh disclosure",
          file=sys.stderr)

    print(f"\n{'='*94}\nFULL-HISTORY CONDITIONAL — non-overlapping {_REBALANCE_EVERY}-session "
          f"rebalances, clustered on rebalance date\n{'='*94}")

    for h in _HORIZONS:
        star = "   <-- TRADED HORIZON" if h == _TRADED else ""
        print(f"\n=== {h}-session excess vs SPY ==={star}")
        arms = {}
        for name, arm in (("CONGRESS", congress), ("CONTROL ", control)):
            diffs, cl = _paired(arm, h)
            if len(diffs) < 3:
                print(f"  {name} spread: insufficient rebalances ({len(diffs)})")
                continue
            r = stats.summarise(diffs, cl, f"{name} spread")
            print(_fmt(r))
            lo = r["mean"] - 1.96 * r["se"]
            hi = r["mean"] + 1.96 * r["se"]
            print(f"      95% CI [{100*lo:>7.3f}%, {100*hi:>7.3f}%]")
            arms[name.strip()] = dict(zip(cl, diffs))

        if len(arms) == 2:
            # PAIRED difference-in-differences. The two arms are computed on
            # the SAME rebalance dates and share each date's market-wide
            # regime -- measured correlation runs 0.74-0.83 -- so quadrature-
            # summing their SEs treats correlated series as independent and
            # inflates the interval roughly 2x. An inflated SE makes a null
            # look WEAKER than it is, so this is not a correction that
            # rescues the interaction; it buries it deeper.
            shared = sorted(set(arms["CONGRESS"]) & set(arms["CONTROL"]))
            dd = [arms["CONGRESS"][c] - arms["CONTROL"][c] for c in shared]
            r = stats.summarise(dd, shared, "INTERACTION")
            lo, hi = r["mean"] - 1.96 * r["se"], r["mean"] + 1.96 * r["se"]
            verdict = "LOWER BOUND ABOVE ZERO" if lo > 0 else "includes zero"
            print(f"  >> INTERACTION (DiD, paired) = {100*r['mean']:>7.3f}%  "
                  f"se={100*r['se']:.3f}%  t={r['t']:>5.2f}  cl={r['clusters']}  "
                  f"MDE={100*r['mde']:.3f}%")
            print(f"      95% CI [{100*lo:>7.3f}%, {100*hi:>7.3f}%]  -- {verdict}")


if __name__ == "__main__":
    main()
