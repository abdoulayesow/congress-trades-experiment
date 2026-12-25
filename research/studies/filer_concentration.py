"""Is the residual edge politician-concentrated? (CH-032, Architect condition)

`RISK_RESEARCH.md` §3.6 locates whatever survives the STOCK Act in filer
identity: the residual is *"small, fragile, and politician-concentrated."*
`STRATEGY_REVIEW.md` §3.3 lists politician concentration as a reshape
candidate. It has never been tested, for a reason the CH-032 Architect
identified: 77 filers over 14 months cannot support a per-filer estimate.

The bulk archive changes that — **263 filers and 3,942 filer-day clusters over
11 years** — and the Architect made this the one condition they would accept
attaching to a `stop` verdict:

    "Run the per-filer conditional over the full history before the operator
    signs. If it returns a filer subset whose interaction lower bound clears
    zero at the traded horizon, I will change my vote and say so in writing."

**The multiplicity trap, and the design that avoids it.** Testing 263 filers
and reporting the best is guaranteed to produce winners from noise — with 263
draws, the max of pure noise clears +2 SE routinely. A strategy could not
trade that anyway: you must pick filers on *past* data. So this is a
persistence test, not a search.

    FORMATION  rank filers on their trend-confirmed excess, first half only
    TEST       measure the top-K subset out-of-sample, second half only

The naive full-sample best filer is also reported, precisely so the gap
between it and the honest out-of-sample number is visible.
"""

import os
import sys
from datetime import date

import pandas as pd
from alpaca.data.enums import Adjustment
from dotenv import load_dotenv

from research.data import bars as bars_mod
from research.data.congress_history import purchase_events
from research.engine import panel as panel_mod
from research.engine import stats
from research.studies.conditional_full import (
    universe, fetch_chunked, _REBALANCE_EVERY, _HORIZONS, _TRADED, _START, _END,
)

# Both of these are arbitrary dials, and an earlier version of this study
# reported a single setting of each as though it were a measurement. It was
# not: at floor 5 the top-10 reads -2.303% on 10 clusters; at floor 8 it reads
# -0.257% on 59. One notch moved the answer by 9x. Every setting is now
# reported, so no reader has to trust that one was not chosen for its result.
_SPLITS = [date(2020, 6, 30), date(2021, 1, 1), date(2021, 6, 30),
           date(2022, 1, 1), date(2022, 6, 30)]
_FLOORS = [5, 8, 12, 15]
_PRIMARY_SPLIT = date(2021, 6, 30)   # the 63/60 midpoint
_PRIMARY_FLOOR = 8                   # lowest floor whose answer is stable
_TOP_K = (5, 10, 25)


def _panel(syms):
    """Point-in-time panel, cached — the build is the expensive step and three
    studies now need the same one."""
    import hashlib
    h = hashlib.sha256("|".join(syms).encode()).hexdigest()[:8]
    cache = os.path.join(os.path.dirname(bars_mod.__file__), "cache",
                         f"panel_full_{h}.csv.gz")
    if os.path.exists(cache):
        print(f"  [cache] {cache}", file=sys.stderr)
        df = pd.read_csv(cache)
        df["as_of"] = pd.to_datetime(df["as_of"]).dt.date
        return df
    b_split = fetch_chunked(syms, Adjustment.SPLIT, "split")
    b_total = fetch_chunked(syms, Adjustment.ALL, "total")
    cal = panel_mod.sessions(b_total)
    df = panel_mod.build(b_split, b_total, cal[::_REBALANCE_EVERY], _HORIZONS)
    df.to_csv(cache, index=False, compression="gzip")
    return df


def main():
    load_dotenv()
    events = purchase_events(min_year=2015)
    syms = universe(events) + ["SPY"]
    df = _panel(syms)
    rows = df.to_dict("records")

    b_total = fetch_chunked(syms, Adjustment.ALL, "total")
    cal = panel_mod.sessions(b_total)
    pos = {d: i for i, d in enumerate(cal)}
    as_ofs = sorted({r["as_of"] for r in rows})

    # (rebalance, ticker) -> set of filers who disclosed it fresh in the window
    fresh = {}
    for tkr, filed, _traded, filer in events.itertuples(index=False):
        i = pos.get(filed)
        if i is None:
            later = [d for d in cal if d >= filed]
            if not later:
                continue
            i = pos[later[0]]
        for t in as_ofs:
            j = pos[t]
            if j - _REBALANCE_EVERY < i <= j:
                fresh.setdefault((t, tkr), set()).add(filer)

    col = f"x{_TRADED}"
    # Control benchmark per rebalance: mean excess of trend-PASS names with
    # NO fresh disclosure. Every filer is measured against the same bar.
    ctrl = {}
    for r in rows:
        if not r.get("trend_ok") or r.get(col) is None or r[col] != r[col]:
            continue
        if (r["as_of"], r["symbol"]) not in fresh:
            ctrl.setdefault(r["as_of"], []).append(r[col])
    ctrl = {k: sum(v) / len(v) for k, v in ctrl.items() if v}

    # Per (filer, rebalance): mean excess of that filer's fresh trend-PASS
    # names, minus the same-date control PASS mean.
    per = {}
    for r in rows:
        if not r.get("trend_ok") or r.get(col) is None or r[col] != r[col]:
            continue
        t = r["as_of"]
        if t not in ctrl:
            continue
        for f in fresh.get((t, r["symbol"]), ()):
            per.setdefault(f, {}).setdefault(t, []).append(r[col])
    per = {f: {t: sum(v) / len(v) - ctrl[t] for t, v in d.items()}
           for f, d in per.items()}

    def slice_at(split):
        f = {k: {t: v for t, v in d.items() if t <= split} for k, d in per.items()}
        t_ = {k: {t: v for t, v in d.items() if t > split} for k, d in per.items()}
        return f, t_

    def topk_test(form, test, floor, k):
        """Out-of-sample mean for the top-k filers ranked on formation, plus
        the PAIRED difference against following every filer. top-K and ALL sit
        on overlapping rebalance dates and are strongly correlated, so an
        unpaired comparison has no valid SE — the same defect corrected in the
        DiD one study earlier, and this is its third instance."""
        elig = {f: d for f, d in form.items() if len(d) >= floor}
        ranked = sorted(elig, key=lambda f: -sum(elig[f].values()) / len(elig[f]))
        top = [f for f in ranked[:k] if test.get(f)]

        tv, tc = [], []
        for f in top:
            for t, v in test[f].items():
                tv.append(v); tc.append(t)
        av, ac = [], []
        for f, d in test.items():
            for t, v in d.items():
                av.append(v); ac.append(t)
        if len(set(tc)) < 3:
            return None
        r = stats.summarise(tv, tc, f"top-{k}")

        # paired difference, per rebalance date
        bt, ba = {}, {}
        for v, c in zip(tv, tc): bt.setdefault(c, []).append(v)
        for v, c in zip(av, ac): ba.setdefault(c, []).append(v)
        sh = sorted(set(bt) & set(ba))
        dd = [sum(bt[c])/len(bt[c]) - sum(ba[c])/len(ba[c]) for c in sh]
        rd = stats.summarise(dd, sh, "diff") if len(sh) >= 3 else None
        return r, rd, len(elig), len(top), ranked, elig

    def persistence(form, test, floor):
        elig = {f: d for f, d in form.items() if len(d) >= floor}
        pairs = [(sum(elig[f].values())/len(elig[f]),
                  sum(test[f].values())/len(test[f]))
                 for f in elig if test.get(f)]
        if len(pairs) < 3:
            return float("nan"), 0
        return stats.spearman_ic([a for a, _ in pairs], [b for _, b in pairs]), len(pairs)

    print(f"\n{'='*96}")
    print(f"FILER CONCENTRATION — {_TRADED}-session trend-confirmed excess vs same-date control")
    print(f"{len(per)} filers, {len(as_ofs)} rebalances. Persistence test, not a search:")
    print(f"filers are ranked on FORMATION only and measured OUT OF SAMPLE.")
    print(f"{'='*96}")

    form, test = slice_at(_PRIMARY_SPLIT)
    res = topk_test(form, test, _PRIMARY_FLOOR, 10)
    _, _, _, _, ranked, elig = res
    print(f"\n--- THE MULTIPLICITY TRAP (in-sample best; NOT a finding) ---")
    for f in ranked[:3]:
        d = elig[f]
        sd = (sum((x - sum(d.values())/len(d))**2 for x in d.values())/max(1, len(d)-1))**0.5
        print(f"    {f[:26]:<28} formation mean={100*sum(d.values())/len(d):>7.3f}%  "
              f"n={len(d):>3}  within-filer sd={100*sd:>6.2f}%")
    allsd = []
    for f, d in elig.items():
        if len(d) > 1:
            m = sum(d.values())/len(d)
            allsd.append((sum((x-m)**2 for x in d.values())/(len(d)-1))**0.5)
    print(f"    ^ maximum of {len(elig)} draws, not an estimate. The ranking selects on a mean")
    print(f"      with no variance penalty, so it selects VOLATILITY: pool mean within-filer")
    print(f"      sd = {100*sum(allsd)/len(allsd):.2f}%.")

    print(f"\n--- FLOOR SENSITIVITY (top-10, split {_PRIMARY_SPLIT}) — the dial that moved the answer ---")
    for floor in _FLOORS:
        r = topk_test(form, test, floor, 10)
        if not r:
            continue
        s, d, ne, nt, _, _ = r
        lo, hi = s["mean"]-1.96*s["se"], s["mean"]+1.96*s["se"]
        mark = "  <-- PRIMARY" if floor == _PRIMARY_FLOOR else ""
        print(f"    floor>={floor:<3} elig={ne:>3}  top10 mean={100*s['mean']:>7.3f}%  "
              f"cl={s['clusters']:>3}  MDE={100*s['mde']:>5.2f}%  "
              f"CI [{100*lo:>7.3f}%, {100*hi:>6.3f}%]{mark}")

    print(f"\n--- SPLIT SENSITIVITY (top-10, floor >= {_PRIMARY_FLOOR}) ---")
    for sp in _SPLITS:
        f2, t2 = slice_at(sp)
        r = topk_test(f2, t2, _PRIMARY_FLOOR, 10)
        ic, npairs = persistence(f2, t2, _PRIMARY_FLOOR)
        if not r:
            continue
        s, d, ne, nt, _, _ = r
        mark = "  <-- midpoint" if sp == _PRIMARY_SPLIT else ""
        print(f"    split {sp}  elig={ne:>3}  top10={100*s['mean']:>7.3f}%  "
              f"cl={s['clusters']:>3}  persistence IC={ic:>+7.4f} (n={npairs}){mark}")

    print(f"\n--- PRIMARY RESULT: floor >= {_PRIMARY_FLOOR}, split {_PRIMARY_SPLIT} ---")
    for k in _TOP_K:
        r = topk_test(form, test, _PRIMARY_FLOOR, k)
        if not r:
            continue
        s, d, ne, nt, _, _ = r
        lo, hi = s["mean"]-1.96*s["se"], s["mean"]+1.96*s["se"]
        t_s = "  n/a" if s["t"] != s["t"] else f"{s['t']:>5.2f}"
        print(f"    top-{k:<3} ({nt:>2} filers)  mean={100*s['mean']:>7.3f}%  cl={s['clusters']:>3}  "
              f"t={t_s}  MDE={100*s['mde']:>5.2f}%  CI [{100*lo:>7.3f}%, {100*hi:>6.3f}%]")
        if d:
            dlo, dhi = d["mean"]-1.96*d["se"], d["mean"]+1.96*d["se"]
            dt = "  n/a" if d["t"] != d["t"] else f"{d['t']:>5.2f}"
            v = "LOWER BOUND ABOVE ZERO" if dlo > 0 else "includes zero"
            print(f"          vs ALL filers (PAIRED): {100*d['mean']:>7.3f}%  cl={d['clusters']:>3}  "
                  f"se={100*d['se']:.3f}%  t={dt}  CI [{100*dlo:.3f}%, {100*dhi:.3f}%] -- {v}")


if __name__ == "__main__":
    main()
