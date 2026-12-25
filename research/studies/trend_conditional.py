"""Does the trend rule separate *conditional on a congressional purchase*?

SELECTOR_STUDY measured the shipped trend rule unconditionally, on a broad
cross-section the system has never traded. The CH-032 Reviewer's objection —
the same category error its predecessor caught on SIGNAL_STUDY — is that a
gate with zero unconditional rank IC can still shift the conditional mean of
a selected subpopulation. That is what conditioning is *for*, and it is the
one thing neither study measured.

This measures it. Same panel layer, same as_of slice, same next-open entry,
same outlier screen — but the rows are congressional purchase events, and a
matched control arm is built from the same names on the same dates *without*
a disclosure.

Two arms, one question each:

  CONGRESS  does trend_ok separate forward excess return, within the
            population the system actually trades?
  CONTROL   does it separate on the same names and dates, absent a
            disclosure? (the interaction check — if the congress arm
            separates and the control does not, the conjunction is real)

Clusters are filer-days: 42 tickers disclosed by one filer on one day are one
observation, not 42. A date-only clustering is reported beside it because
`(filer, date)` treats two filers on one day as independent, which they are
not if both are reacting to the same news.
"""

import os
import sqlite3
import sys
from collections import defaultdict
from datetime import date, timedelta

from alpaca.data.enums import Adjustment
from dotenv import load_dotenv

from research.data import bars as bars_mod
from research.engine import panel as panel_mod
from research.engine import stats

# SMA-50 needs 50 sessions; 200 calendar days is a comfortable margin for
# holidays and thin names without dragging the fetch out.
_WARMUP_DAYS = 200

# `panel.build` drops any as_of within max(horizons)+1 sessions of the calendar
# end. With 21 in the list that silently discards every disclosure date after
# ~2026-07-14 — including 2026-07-21, which alone carries 303 of 958 events
# (31.6% of the sample). Running to the traded horizon only re-admits them.
# Set CONDITIONAL_HORIZONS=5,10,15 to measure the full sample at 15 sessions.
_HORIZONS = [int(h) for h in
             os.environ.get("CONDITIONAL_HORIZONS", "5,10,15,21").split(",")]

# The bot's mean hold across its five closed cycles is 14.2-14.9 calendar
# days. 15 sessions is the horizon this system actually trades; the others
# are reported so the answer cannot be horizon-shopped after the fact.
_TRADED_HORIZON = 15

_DB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..",
                   "captrader.db")


def purchase_events(db_path=_DB):
    """(ticker, disclosure_date, filer) for every congressional purchase.

    Read-only. The research harness never writes to the bot's database.
    """
    conn = sqlite3.connect(f"file:{os.path.abspath(db_path)}?mode=ro", uri=True)
    rows = conn.execute(
        "SELECT DISTINCT ticker, disclosure_date, politician_name "
        "FROM signals WHERE transaction_type='Purchase' "
        "AND ticker IS NOT NULL AND disclosure_date IS NOT NULL"
    ).fetchall()
    conn.close()

    out = []
    for ticker, disc, filer in rows:
        try:
            d = date.fromisoformat(str(disc)[:10])
        except ValueError:
            continue
        out.append((ticker.strip().upper(), d, filer))
    return out


def _fmt(r, extra="", suppress_t=False):
    t = "  sup" if suppress_t else ("  n/a" if r["t"] != r["t"] else f"{r['t']:>5.2f}")
    return (f"    {r['label']:<26} n={r['n']:>5}  cl={r['clusters']:>4}  "
            f"mean={100*r['mean']:>7.3f}%  se={100*r['se']:>6.3f}%  "
            f"t={t}  MDE={100*r['mde']:>6.2f}%  hit={100*r['hit_rate']:>5.1f}%{extra}")


def _arm(rows, horizon, cluster_key):
    """Split one arm by trend_ok and return (passed, failed, spread)."""
    col = f"x{horizon}"
    ok = [(r[col], cluster_key(r)) for r in rows
          if r.get("trend_ok") and r.get(col) is not None and r[col] == r[col]]
    no = [(r[col], cluster_key(r)) for r in rows
          if not r.get("trend_ok") and r.get(col) is not None and r[col] == r[col]]

    res_ok = stats.summarise([v for v, _ in ok], [c for _, c in ok], "trend PASS")
    res_no = stats.summarise([v for v, _ in no], [c for _, c in no], "trend FAIL")

    # Spread with a clustered SE, paired by cluster: the difference of two
    # clustered means is not itself clustered correctly, so the per-cluster
    # difference is formed first and then averaged.
    by_ok, by_no = defaultdict(list), defaultdict(list)
    for v, c in ok:
        by_ok[c].append(v)
    for v, c in no:
        by_no[c].append(v)
    shared = sorted(set(by_ok) & set(by_no))
    diffs = [sum(by_ok[c]) / len(by_ok[c]) - sum(by_no[c]) / len(by_no[c])
             for c in shared]
    # Requiring a cluster to hold BOTH a PASS and a FAIL name drops every
    # single-ticker filer-day, so the paired figure is the WITHIN-BATCH
    # spread among multi-ticker filers -- a non-random subsample selected
    # toward Armstrong-class batch events, which is the same pathology that
    # produced SIGNAL_STUDY 3.1's +1.23% -> +0.09% collapse. Counted, not
    # silent.
    res_sp = stats.summarise(diffs, shared, "SPREAD (within-batch)") if diffs else None
    if res_sp is not None:
        res_sp["dropped_single"] = len(set(by_ok) | set(by_no)) - len(shared)
    return res_ok, res_no, res_sp


def main():
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "..", "..", ".env"))

    events = purchase_events()
    tickers = sorted({t for t, _, _ in events})
    as_ofs = sorted({d for _, d, _ in events})
    print(f"Congressional purchase events: {len(events):,} over "
          f"{len(tickers)} tickers and {len(as_ofs)} disclosure dates",
          file=sys.stderr)

    start = min(as_ofs) - timedelta(days=_WARMUP_DAYS)
    # Pinned, never date.today(). `bars.fetch` keys its cache on `label`
    # alone -- not on the symbol list, range, feed or adjustment -- so a
    # moving end date silently pins the cache to whichever day the study
    # first ran, and a later reader cannot tell which day that was.
    end = date(2026, 8, 14)
    syms = tickers + ["SPY"]

    # Distinct cache labels. `bars.fetch` keys its cache on `label` alone —
    # not on the symbol list, range, feed or adjustment — so reusing another
    # study's label would silently return that study's universe.
    print("Fetching SPLIT bars (indicators)...", file=sys.stderr)
    b_split = bars_mod.fetch(syms, start, end, Adjustment.SPLIT,
                             label="cond_split")
    print("Fetching ALL bars (returns)...", file=sys.stderr)
    b_total = bars_mod.fetch(syms, start, end, Adjustment.ALL,
                             label="cond_total")

    print("Building panel (as_of slice enforced at the panel layer)...",
          file=sys.stderr)
    df = panel_mod.build(b_split, b_total, as_ofs, _HORIZONS)
    print(f"  panel rows: {len(df):,}", file=sys.stderr)

    # Tag each (as_of, symbol) as a congress event or a same-date control.
    ev_filer = {}
    for t, d, f in events:
        ev_filer.setdefault((d, t), f)

    rows = df.to_dict("records")
    congress, control = [], []
    for r in rows:
        key = (r["as_of"], r["symbol"])
        if key in ev_filer:
            r["filer"] = ev_filer[key]
            congress.append(r)
        else:
            control.append(r)

    # Attrition, counted rather than silent. `panel.build` skips an as_of when
    # it is missing from the calendar (filing dates fall on weekends) or within
    # max(horizons)+1 sessions of the end. A silently halved sample is
    # indistinguishable from a legitimately small one, which is the exact
    # failure mode panel.build's own `failures` counter exists to prevent.
    analysed = sorted({r["as_of"] for r in rows})
    dropped_dates = [d for d in as_ofs if d not in set(analysed)]
    ev_in = len(ev_filer)
    ev_out = len(congress)
    print(f"  as_of dates: {len(as_ofs)} fed -> {len(analysed)} analysed "
          f"({len(dropped_dates)} dropped)", file=sys.stderr)
    if analysed:
        print(f"  ANALYSED RANGE: {analysed[0]} -> {analysed[-1]}  "
              f"(event range was {as_ofs[0]} -> {as_ofs[-1]})", file=sys.stderr)
    lost = sum(1 for (d, t) in ev_filer if d in set(dropped_dates))
    print(f"  events: {ev_in} fed -> {ev_out} rows  "
          f"({lost} lost to dropped dates = {100*lost/ev_in:.1f}%)",
          file=sys.stderr)
    print(f"  congress arm: {len(congress):,} rows   "
          f"control arm: {len(control):,} rows", file=sys.stderr)

    by_filer_day = lambda r: (r.get("filer"), r["as_of"])
    by_day = lambda r: r["as_of"]
    # Disclosure dates arrive ~7/month, so 15- and 21-session forward windows
    # from adjacent dates overlap almost completely. Filer-day and date-only
    # clustering absorb correlation *within* a date and none of it *across*
    # dates, so both understate the SE on the longer horizons: the same market
    # move is counted once per disclosure date that saw it. SELECTOR_STUDY
    # avoided this by construction with non-overlapping monthly rebalances.
    # Month clustering is the coarsest honest correction available here.
    by_month = lambda r: (r["as_of"].year, r["as_of"].month)

    for horizon in _HORIZONS:
        star = "   <-- TRADED HORIZON" if horizon == _TRADED_HORIZON else ""
        print(f"\n=== {horizon}-session excess vs SPY ==={star}")

        spreads = {}
        for arm_name, arm_rows, key, keyname in (
            ("CONGRESS", congress, by_filer_day, "filer-day  [overlapping]"),
            ("CONGRESS", congress, by_day, "date-only   [overlapping]"),
            ("CONGRESS", congress, by_month, "MONTH       [overlap-corrected]"),
            ("CONTROL ", control, by_day, "date-only   [overlapping]"),
            ("CONTROL ", control, by_month, "MONTH       [overlap-corrected]"),
        ):
            ok, no, sp = _arm(arm_rows, horizon, key)
            print(f"  {arm_name}  (clusters = {keyname})")
            # t on the ARM MEANS is suppressed. `clustered_mean` returns a
            # row-weighted grand mean, and its SE is non-monotone as clusters
            # coarsen (congress 15d PASS: 0.707% at 72 clusters -> 0.604% at
            # 13). A variance estimate that SHRINKS when 59 clusters are
            # removed is measuring degrees of freedom, not between-cluster
            # variance. The spread and the interaction are cluster-weighted
            # and keep their t.
            print(_fmt(ok, suppress_t=True))
            print(_fmt(no, suppress_t=True))
            if sp:
                print(_fmt(sp) + f"   [drops {sp['dropped_single']} single-ticker clusters]")
                spreads[(arm_name.strip(), keyname.split()[0])] = sp
            else:
                print("    SPREAD (paired)            no shared clusters")

        # Difference-in-differences: the study's actual question. "Does the
        # trend rule separate MORE on congress events than on the same names,
        # same dates, without one?" The arms share dates and are positively
        # correlated, so the independence SE is an upper bound on the true SE
        # and the |se1-se2| form is the most favourable value arithmetically
        # available. Both are reported; a null under both is a null.
        for clus in ("MONTH", "date-only"):
            cg, ct = spreads.get(("CONGRESS", clus)), spreads.get(("CONTROL", clus))
            if not (cg and ct):
                continue
            did = cg["mean"] - ct["mean"]
            se_hi = (cg["se"] ** 2 + ct["se"] ** 2) ** 0.5   # independent
            se_lo = abs(cg["se"] - ct["se"])                 # perfectly correlated
            t_lo = did / se_hi if se_hi else float("nan")
            t_hi = did / se_lo if se_lo else float("inf")
            print(f"    >> INTERACTION (DiD, {clus:<9}) = {100*did:>7.3f}%   "
                  f"t in [{t_lo:.2f}, {t_hi:.2f}]")

    # Reported as NOT MEASURABLE, not as a number. Median tickers per
    # disclosure date is 3.0, and spearman_ic on three points takes values in
    # {-1, -0.5, 0, +0.5, +1} -- hence se ~0.075 and MDE ~0.21 against a
    # 0.045 bar, underpowered ~5x. Printing a mean invites a comparison with
    # SELECTOR_STUDY's 369-name cross-sections that is not available.
    print("\nRank IC, congress arm — NOT MEASURABLE at this n (MDE ~0.21 vs a "
          "0.045 bar); values shown for completeness only:")
    for horizon in _HORIZONS:
        col = f"x{horizon}"
        per_cluster = []
        grouped = defaultdict(list)
        for r in congress:
            if r.get(col) is not None and r[col] == r[col] and r.get("mom_score") is not None:
                grouped[(r.get("filer"), r["as_of"])].append((r["mom_score"], r[col]))
        for c, pairs in grouped.items():
            if len(pairs) >= 3:
                ic = stats.spearman_ic([a for a, _ in pairs], [b for _, b in pairs])
                if ic == ic:
                    per_cluster.append((ic, c))
        if per_cluster:
            res = stats.summarise([v for v, _ in per_cluster],
                                  [c for _, c in per_cluster], f"IC {horizon}d")
            print(_fmt(res))
        else:
            print(f"    IC {horizon}d: no cluster had >=3 names to rank")


if __name__ == "__main__":
    main()
