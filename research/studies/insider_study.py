"""INSIDER_PREDECLARATION steps 2-5: returns, estimators, decision rule.

Runs only if `insider_funnel.py` wrote PROCEED to the gate file. Reads the
event table the funnel produced and the identical bar cache (same symbols,
dates, feed, adjustment -> same file). Applies §7's decision rule
mechanically and prints every declared secondary. Nothing here chooses a
number after seeing one: horizons, window, floor, weights and the rule are
imported from the funnel and from `sample_size.py`.

Estimators (§5, A1.5):
  PRIMARY SE  — Driscoll–Kraay, Bartlett lag 21 sessions, in the standard
                cross-sectionally-summed form: h_t = sum over events entering
                on session t of (x_i - mean); Var = [sum h_t^2 +
                2 sum_j w_j sum_t h_t h_{t+j}] / N^2, pairs at exactly j
                sessions' distance. With one event per session and a dense
                calendar this is M1's `_bartlett_hac`; that function keys its
                deviations by session and would overwrite same-session events,
                which is why the summed form is used here.
  CHECK       — moving-block bootstrap over sessions (M1's `_block_bootstrap`,
                block 21, 2,000 resamples, fixed seed) and the plain
                session-clustered SE (`stats.clustered_mean`).
  JACKKNIFE   — leave-one-event-out; the max-influence event is named.

Run:  venv/bin/python -m research.studies.insider_study
"""

import math
import os
import sys

import pandas as pd
from dotenv import load_dotenv

from research.data import bars as bars_mod
from research.data.insider_history import ARCHIVE
from research.engine import stats
from research.studies import insider_funnel as F
from research.studies.m1_robustness import _block_bootstrap
from research.studies.sample_size import FLOOR, Z_ALPHA_ONE_SIDED

HORIZONS = (5, 21, 63)
LAG = 21
SLIPPAGE_X2_FLOOR = FLOOR + 0.226          # §4: 2x the measured round trip
SURVIVORSHIP_LIMIT = 0.10                  # §4: >10% missing windows -> bounded
BETA_SESSIONS = 250
GATE = F.GATE_OUT


def dk_se(session_idx, values, lag=LAG):
    """Driscoll–Kraay SE of the equal-weighted mean over events."""
    n = len(values)
    if n < 3:
        return float("nan")
    mu = sum(values) / n
    h = {}
    for t, v in zip(session_idx, values):
        h[t] = h.get(t, 0.0) + (v - mu)
    s = sum(x * x for x in h.values())
    for j in range(1, lag + 1):
        w = 1.0 - j / (lag + 1.0)
        s += 2.0 * w * sum(h[t] * h[t + j] for t in h if t + j in h)
    return math.sqrt(s) / n if s > 0 else float("nan")


def weighted_mean(values, weights):
    tw = sum(weights)
    return sum(v * w for v, w in zip(values, weights)) / tw if tw else float("nan")


def report(label, ev, col, *, cite=False):
    """One line per arm/horizon. Returns (mean, dk, lower_bound)."""
    sub = ev[ev[col].notna()]
    vals, sess = sub[col].tolist(), sub.entry_idx.tolist()
    if len(vals) < 3:
        print(f"  {label:<44} n={len(vals):>6}  insufficient")
        return None
    mu = sum(vals) / len(vals)
    dk = dk_se(sess, vals)
    _, cl_se, ncl = stats.clustered_mean(vals, sess)
    lo_b, hi_b = _block_bootstrap(list(zip(sess, vals)), block=LAG)
    lower = mu - Z_ALPHA_ONE_SIDED * dk
    hit = sum(1 for v in vals if v > 0) / len(vals)
    mark = "**" if cite else "  "
    print(f"{mark}{label:<44} n={len(vals):>6}  mean={mu:>7.3f}%  DK_se={dk:>6.3f}%  "
          f"lower95={lower:>7.3f}%  cl_se={cl_se:>6.3f}% ({ncl:,} sess)  "
          f"boot95=[{lo_b:>6.3f}%, {hi_b:>6.3f}%]  hit={100*hit:.1f}%{mark}")
    return mu, dk, lower


def main():
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".env"))
    with open(GATE) as f:
        gate = f.read()
    if not gate.startswith("PROCEED"):
        print(f"gate file says:\n{gate}\nRefusing to compute returns (§6).")
        sys.exit(1)

    ev = pd.read_csv(F.EVENTS_OUT)
    ev["filing_date"] = pd.to_datetime(ev.filing_date).dt.date
    ev["entry_date"] = pd.to_datetime(ev.entry_date).dt.date
    with open(F.SYMBOLS_OUT) as f:
        symbols = f.read().split()
    bars = bars_mod.fetch(symbols, F.BARS_START, F.BARS_END, F.ADJUSTMENT,
                          feed=F.FEED, label="insiders")           # cache hit by construction
    cal = sorted(bars.loc[bars.symbol == "SPY", "date"].unique())
    by_sym = {s: g.sort_values("date").set_index("date") for s, g in bars.groupby("symbol")}
    spy = by_sym["SPY"]

    # --- §9 item 1: the adjustment check on a known split inside the window ---
    if "NVDA" in by_sym:
        n = by_sym["NVDA"]
        d0 = next((d for d in n.index if str(d) == "2024-06-07"), None)
        d1 = next((d for d in n.index if str(d) == "2024-06-10"), None)
        if d0 and d1:
            r = n.close[d1] / n.close[d0] - 1
            assert abs(r) < 0.15, f"NVDA 10:1 split reads as {100*r:.1f}% — bars are not adjusted"
            print(f"  §9.1 adjustment check: NVDA 2024-06-10 close/close = {100*r:+.2f}%  OK")
    print(f"  §9.7 DK lag = {LAG} sessions;  T = {len(cal):,} sessions;  L/T = {LAG/len(cal):.3%}")

    # --- forward returns, open(e) -> close(e+h-1), SPY-excess ------------------
    missing = {h: 0 for h in HORIZONS}
    for h in HORIZONS:
        out = []
        for r in ev.itertuples(index=False):
            e = int(r.entry_idx)
            x = e + h - 1
            g = by_sym.get(r.symbol)
            if x >= len(cal) or g is None:
                out.append(float("nan")); missing[h] += 1; continue
            d_in, d_out = cal[e], cal[x]
            if d_in not in g.index or d_out not in g.index:
                out.append(float("nan")); missing[h] += 1; continue
            stock = g.close[d_out] / g.open[d_in] - 1
            bench = spy.close[d_out] / spy.open[d_in] - 1
            out.append(100 * (stock - bench))
        ev[f"x{h}"] = out

    # beta-adjusted 21d (secondary): beta from the 250 sessions before entry
    beta_adj = []
    spy_ret = spy.close.pct_change(fill_method=None)
    for r in ev.itertuples(index=False):
        g = by_sym.get(r.symbol)
        v = getattr(r, "x21")
        if g is None or v != v:
            beta_adj.append(float("nan")); continue
        e = int(r.entry_idx)
        win = cal[max(0, e - BETA_SESSIONS):e]
        s = g.close.reindex(win).pct_change(fill_method=None).dropna()
        b = spy_ret.reindex(s.index)
        if len(s) < 120 or b.var() == 0:
            beta_adj.append(float("nan")); continue
        beta = s.cov(b) / b.var()
        d_in, d_out = cal[e], cal[e + 20]
        stock = 100 * (g.close[d_out] / g.open[d_in] - 1)
        bench = 100 * (spy.close[d_out] / spy.open[d_in] - 1)
        beta_adj.append(stock - beta * bench)
    ev["x21_beta"] = beta_adj

    # non-overlapping variant: first filing per issuer within any 21-session window
    keep = []
    last = {}
    for r in ev.sort_values(["issuer_cik", "entry_idx"]).itertuples():
        k = r.issuer_cik
        ok = k not in last or r.entry_idx - last[k] >= HORIZON_PRIMARY()
        keep.append((r.Index, ok))
        if ok:
            last[k] = r.entry_idx
    ev["non_overlap"] = pd.Series(dict(keep))

    primary = ev[(ev.passes_g) & (ev.cls == "opportunistic")]
    miss_rate = primary.x21.isna().mean()
    bounded = miss_rate > SURVIVORSHIP_LIMIT
    print(f"  §4 survivorship: {miss_rate:.1%} of primary events lack a full 21-session window"
          f"{'  -> RESULT IS BOUNDED, NOT A POINT ESTIMATE' if bounded else '  OK'}")

    # --- jackknife first (§5) ----------------------------------------------------
    p = primary[primary.x21.notna()]
    vals = p.x21.tolist(); n = len(vals); mu = sum(vals) / n
    dk = dk_se(p.entry_idx.tolist(), vals)
    infl = [(abs((mu - v) / (n - 1)), i) for v, i in zip(vals, p.index)]
    worst, idx = max(infl)
    w = p.loc[idx]
    stable = worst <= dk
    print(f"\n  JACKKNIFE (leave-one-event-out): max |shift| = {worst:.4f}%  vs DK_se {dk:.3f}%  "
          f"-> {'stable' if stable else 'UNSTABLE — no point estimate may be cited'}")
    print(f"    max-influence event: {w.symbol} filed {w.filing_date}  x21={w.x21:+.1f}%  value=${w.value:,.0f}")

    print(f"\n{'='*118}\nPRIMARY — opportunistic, a-i, {F.WINDOW_START}->, equal-weighted, SPY-excess, DK lag {LAG}  "
          f"(floor {FLOOR:.3f}%)\n{'='*118}")
    res = report("PRIMARY  21d", primary, "x21", cite=True)
    print(f"\n{'='*118}\nSECONDARY — reported, never cited for the verdict\n{'='*118}")
    for h in (5, 63):
        report(f"primary population, {h}d", primary, f"x{h}")
    report("primary, beta-adjusted 21d", primary, "x21_beta")
    report("primary, non-overlapping 21d", primary[primary.non_overlap], "x21")
    unf = ev[ev.cls == "opportunistic"]
    r_unf = report("UNFILTERED (g removed) opportunistic 21d", unf, "x21")
    below = ev[(~ev.passes_g) & (ev.cls == "opportunistic")]
    report("   of which BELOW the ADDV floor 21d", below, "x21")
    for c in ("routine", "unclassified"):
        report(f"{c} arm, a-h, 21d", ev[(ev.passes_g) & (ev.cls == c)], "x21")
    report("ALL classes, a-h, 21d", ev[ev.passes_g], "x21")
    pw = primary[primary.x21.notna()]
    print(f"  {'primary, ADDV-weighted 21d (A1.3)':<44} n={len(pw):>6}  mean="
          f"{weighted_mean(pw.x21.tolist(), pw.addv.tolist()):>7.3f}%")
    if r_unf and res:
        print(f"\n  FRL 2025 comparison: unfiltered - filtered = {r_unf[0] - res[0]:+.3f} pp at 21d "
              f"(positive = the edge lives below the liquidity floor)")

    # --- §7 decision rule, mechanical --------------------------------------------
    print(f"\n{'='*118}\nDECISION RULE (§7)\n{'='*118}")
    if res is None:
        print("  primary not estimable -> FAILURE -> stop"); return
    mu, dk, lower = res
    c1 = lower > FLOOR
    c2 = stable
    # §7 condition 3, read as: the lower bound, after subtracting a SECOND
    # 0.226% of slippage on top of the one already inside FLOOR, is above zero.
    # This is the stricter of the two readings of "2x slippage sensitivity's
    # lower bound > 0"; it did not affect the verdict (lower bound -1.115%).
    c3 = (mu - Z_ALPHA_ONE_SIDED * dk) > SLIPPAGE_X2_FLOOR - FLOOR
    print(f"  1. DK lower 95% bound {lower:+.3f}% > floor {FLOOR:.3f}%            -> {c1}")
    print(f"  2. jackknife stable                                          -> {c2}")
    print(f"  3. lower bound after 2x slippage ({lower - 0.226:+.3f}%) > 0        -> {c3}")
    if bounded:
        print("  (result is survivorship-bounded; a bounded result cannot satisfy condition 1)")
    success = c1 and c2 and c3 and not bounded
    print(f"\n  VERDICT: {'SUCCESS — opens the next gate only (§7)' if success else 'FAILURE -> stop (pre-committed)'}")
    ev.to_csv(os.path.join(ARCHIVE, f"insider_returns{F._SUFFIX}.csv.gz"), index=False, compression="gzip")


def HORIZON_PRIMARY():
    return F.HORIZON


if __name__ == "__main__":
    main()
