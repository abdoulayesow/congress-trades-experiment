"""M1 — robustness of the conditioned selector estimate (CH-032 Reviewer).

Pre-declaration filed before this ran: see M1_PREDECLARATION.md. Primary
estimator is Driscoll-Kraay (Bartlett, lag 15 sessions); the moving-block
bootstrap is a reported check, not the citation. Running several estimators
and quoting the narrowest is forbidden, so every one appears below.

Three questions, in the Reviewer's order of decisiveness:

  JACKKNIFE   does dropping one filer-day move the estimate by more than its
              own SE? If so the sample measures nothing and the SE work is
              moot, whatever it returns.
  ARMSTRONG   all vs ex-Armstrong, per SIGNAL_STUDY 3.1 precedent. One filer
              holds 33% of the analysed sample.
  DK / BOOT   an estimator between the two extremes already reported
              (filer-day, understated; month, maximally conservative).

Defect F is fixed here: rows are gated per-horizon rather than on
max(horizons), so a horizon list can no longer move the sample.
"""

import math
import os
import sys
from collections import defaultdict

from alpaca.data.enums import Adjustment
from dotenv import load_dotenv

from research.data import bars as bars_mod
from research.engine import panel as panel_mod
from research.engine import stats
from research.studies.trend_conditional import purchase_events, _WARMUP_DAYS

_HORIZON = 15
# Bartlett lag. The pre-declaration named 15 sessions to match the horizon;
# the Reviewer withdrew that on audit, because at T ~ 50 irregular dates
# L/T ~ 30% violates the L << T requirement HAC consistency rests on. The
# standard automatic rule at T=50 gives ~4. Recorded rather than silently
# swapped: the declared value was wrong and this is the admissible one.
_LAG = 4
_BLOCK = 15               # moving-block length, in SESSIONS (see _block_bootstrap)
_RESAMPLES = 2000
_SEED = 20260815          # fixed: the study must reproduce exactly


def _bartlett_hac(series, lag=_LAG):
    """Driscoll-Kraay SE for the mean of an irregularly-dated series.

    `series` is [(session_index, value)]. Autocovariances accumulate over
    SESSION distance, not observation index, because disclosure dates are
    irregularly spaced -- two observations three rows apart may be one session
    or forty apart, and treating them alike is what a naive HAC would do.
    """
    if len(series) < 3:
        return float("nan")
    vals = [v for _, v in series]
    T = len(vals)
    mu = sum(vals) / T
    dev = {i: v - mu for i, v in series}
    idx = sorted(dev)

    g0 = sum(d * d for d in dev.values()) / T
    S = g0
    for j in range(1, lag + 1):
        w = 1.0 - j / (lag + 1.0)
        acc, npair = 0.0, 0
        for i in idx:
            if i + j in dev:
                acc += dev[i] * dev[i + j]
                npair += 1
        if npair:
            # acc/npair, NOT acc/T. gamma(j) estimates E[dev_t * dev_{t+j}],
            # and only `npair` pairs exist at exactly j sessions' distance.
            # Dividing by T was a bug: with 50 filer-days scattered over 259
            # sessions most j in [1,L] have npair of 0-3, so every term was
            # shrunk by ~npair/T and the serial-correlation correction was
            # annihilated -- leaving approximately the i.i.d. SE wearing a
            # HAC label. It returned 1.008% against a plain cluster SE of
            # 1.350%; a HAC correction for positively dependent data should
            # be >= the uncorrected SE, and coming back BELOW it was the tell.
            S += 2.0 * w * (acc / npair)
    return math.sqrt(S / T) if S > 0 else float("nan")


def _block_bootstrap(series, block=_BLOCK, reps=_RESAMPLES, seed=_SEED):
    """Moving-block bootstrap percentile CI for the mean. Deterministic LCG.

    `random` is stdlib, but a fixed explicit generator makes the resampling
    reproducible from the seed alone without depending on Python's PRNG
    internals staying stable across versions.
    """
    if len(series) < 3:
        return float("nan"), float("nan")
    # Blocks are SESSION windows, not observation windows. Slicing `block`
    # consecutive observations was a bug: 15 consecutive filer-days span ~78
    # sessions, over-blocking ~5x and leaving only ceil(50/15)=4 draws per
    # resample. Blocks are now built by session distance, so a block covers
    # exactly `block` sessions however many observations fall inside it.
    pts = sorted(series)
    n = len(pts)
    starts = [i for i, _ in pts]
    blocks = [[v for j, v in pts if s <= j < s + block] for s in starts]
    blocks = [b for b in blocks if b]
    mean_len = sum(len(b) for b in blocks) / len(blocks)
    nblocks = max(1, int(round(n / mean_len)))
    state = seed
    means = []
    for _ in range(reps):
        draw = []
        for _b in range(nblocks):
            state = (1103515245 * state + 12345) % (2 ** 31)
            draw.extend(blocks[state % len(blocks)])
        if not draw:
            continue
        means.append(sum(draw) / len(draw))
    means.sort()
    return means[int(0.025 * reps)], means[int(0.975 * reps)]


def _paired_spread(rows, key, horizon, sess):
    """Per-cluster (PASS mean - FAIL mean), cluster-weighted. Returns
    [(session_index, diff, cluster)] so every estimator sees the same input."""
    col = f"x{horizon}"
    byo, byn, when = defaultdict(list), defaultdict(list), {}
    for r in rows:
        v = r.get(col)
        if v is None or v != v:
            continue
        c = key(r)
        when[c] = sess.get(r["as_of"], -1)
        (byo if r.get("trend_ok") else byn)[c].append(v)
    out = []
    for c in sorted(set(byo) & set(byn), key=lambda k: when[k]):
        out.append((when[c],
                    sum(byo[c]) / len(byo[c]) - sum(byn[c]) / len(byn[c]),
                    c))
    return out


def main():
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "..", "..", ".env"))
    from datetime import date, timedelta

    events = purchase_events()
    tickers = sorted({t for t, _, _ in events})
    as_ofs = sorted({d for _, d, _ in events})
    syms = tickers + ["SPY"]

    b_split = bars_mod.fetch(syms, min(as_ofs) - timedelta(days=_WARMUP_DAYS),
                             date(2026, 8, 14), Adjustment.SPLIT, label="cond_split")
    b_total = bars_mod.fetch(syms, min(as_ofs) - timedelta(days=_WARMUP_DAYS),
                             date(2026, 8, 14), Adjustment.ALL, label="cond_total")

    # DEFECT F FIX: gate on the horizon actually being analysed (15), not on
    # max(all horizons). With 21 in the list, panel.build silently discarded
    # every as_of after ~2026-07-14 -- including Armstrong's 303 events.
    df = panel_mod.build(b_split, b_total, as_ofs, [_HORIZON])
    rows = df.to_dict("records")

    cal = panel_mod.sessions(b_total)
    sess = {d: i for i, d in enumerate(cal)}
    analysed = sorted({r["as_of"] for r in rows})
    print(f"analysed {len(analysed)} as_of dates, {analysed[0]} -> {analysed[-1]}, "
          f"{len(rows):,} panel rows   [defect F fixed: gated on h={_HORIZON}]",
          file=sys.stderr)

    ev = {}
    for t, d, f in events:
        ev.setdefault((d, t), f)
    congress = [dict(r, filer=ev[(r["as_of"], r["symbol"])]) for r in rows
                if (r["as_of"], r["symbol"]) in ev]
    control = [r for r in rows if (r["as_of"], r["symbol"]) not in ev]
    print(f"congress {len(congress):,} rows / control {len(control):,} rows",
          file=sys.stderr)

    fd = lambda r: (r.get("filer"), r["as_of"])
    day = lambda r: r["as_of"]

    def report(label, series):
        vals = [v for _, v, _ in series]
        if len(vals) < 3:
            print(f"  {label:<34} insufficient clusters ({len(vals)})")
            return None
        m = sum(vals) / len(vals)
        _, se_cl, ncl = stats.clustered_mean(vals, [c for _, _, c in series])
        dk = _bartlett_hac([(i, v) for i, v, _ in series])
        lo, hi = _block_bootstrap([(i, v) for i, v, _ in series])
        print(f"  {label:<34} mean={100*m:>7.3f}%  cl={ncl:>3}  "
              f"clustered_se={100*se_cl:>6.3f}%  "
              f"**DK_se={100*dk:>6.3f}%**  boot95=[{100*lo:>7.3f}%, {100*hi:>6.3f}%]")
        return m, dk, series

    print(f"\n{'='*96}\nM1 — congress arm, {_HORIZON}-session traded horizon. "
          f"PRIMARY = Driscoll-Kraay (Bartlett, lag {_LAG} sessions).\n{'='*96}")

    cg = _paired_spread(congress, fd, _HORIZON, sess)
    ct = _paired_spread(control, day, _HORIZON, sess)
    res_cg = report("CONGRESS spread (filer-day)", cg)
    res_ct = report("CONTROL  spread (date)", ct)

    print("\n--- all vs ex-Armstrong (SIGNAL_STUDY 3.1 precedent) ---")
    ex = [r for r in congress if r.get("filer") != "Alan Armstrong"]
    n_arm = len(congress) - len(ex)
    print(f"  Armstrong rows: {n_arm} of {len(congress)} "
          f"({100*n_arm/max(1,len(congress)):.1f}% of the congress arm)")
    report("CONGRESS spread (ex-Armstrong)",
           _paired_spread(ex, fd, _HORIZON, sess))

    print("\n--- leave-one-cluster-out jackknife (filer-days) ---")
    if res_cg:
        m_full, dk_full, series = res_cg
        loo = []
        for _, _, drop in series:
            rest = [(i, v) for i, v, c in series if c != drop]
            if rest:
                loo.append((sum(v for _, v in rest) / len(rest), drop))
        loo.sort()
        lo_m, lo_c = loo[0]
        hi_m, hi_c = loo[-1]
        span = hi_m - lo_m
        print(f"  full-sample mean      : {100*m_full:>7.3f}%   DK se = {100*dk_full:.3f}%")
        print(f"  jackknife range       : [{100*lo_m:>7.3f}%, {100*hi_m:>7.3f}%]  "
              f"span={100*span:.3f}%")
        print(f"  max-influence cluster : {hi_c}  (dropping it moves the mean to "
              f"{100*hi_m:.3f}%)")
        print(f"  most-negative drop    : {lo_c}")
        verdict = ("SAMPLE MEASURES NOTHING — span exceeds one DK SE"
                   if span > dk_full else
                   "span within one DK SE — estimate is not one-cluster-driven")
        print(f"  >> PRE-REGISTERED READING: {verdict}")

    if res_cg and res_ct:
        m1, dk1, _ = res_cg
        m2, dk2, _ = res_ct
        did = m1 - m2
        se_hi = math.sqrt(dk1 ** 2 + dk2 ** 2)
        print(f"\n--- interaction (DiD), DK standard errors ---")
        print(f"  congress {100*m1:.3f}%  -  control {100*m2:.3f}%  =  "
              f"**{100*did:.3f}%**   DK se={100*se_hi:.3f}%   t={did/se_hi:.2f}")

    print("\n--- accrual: clusters needed vs available (Reviewer condition #3) ---")
    if res_cg:
        _, dk_full, series = res_cg
        G = len(series)
        span_years = (series[-1][0] - series[0][0]) / 252.0
        rate = G / span_years if span_years > 0 else float("nan")
        print(f"  observed: {G} filer-day clusters over {span_years:.2f}y "
              f"= {rate:.1f}/year")
        for eff in (2.5, 1.0, 0.25):
            need = G * (stats._MDE_Z * dk_full * math.sqrt(G) / (eff / 100.0)) ** 2 / G
            need = (stats._MDE_Z * dk_full * math.sqrt(G) / (eff / 100.0)) ** 2
            print(f"  to detect {eff:>4.2f}%/signal at 80% power: "
                  f"{need:>9.0f} clusters = {need/rate:>8.1f} years")


if __name__ == "__main__":
    main()
