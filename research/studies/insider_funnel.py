"""INSIDER_PREDECLARATION step 1: the funnel and the power gate.

**No forward return is computed here.** This script applies §2's inclusion
conditions in their declared order, prints the survivor count at every step,
classifies insiders by the Cohen–Malloy–Pomorski rule, and decides §6's power
gate — all before any return exists. Bars are fetched only for the level
checks §2d/§2g/§2h need (tradability, average daily dollar volume, entry
price); the same request is reused unchanged by `insider_study.py`, so the
study reads the identical cache file.

Output: `research/data/archive/insider_events.csv.gz` — one row per
issuer × filing-date event that survives §2a–h, with its class from §2i, and
`insider_symbols.txt`, the exact symbol list the bars were fetched for.

Run:  venv/bin/python -m research.studies.insider_funnel
"""

import os
import re
import sys
from collections import defaultdict
from datetime import date

import pandas as pd
from alpaca.data.enums import Adjustment, DataFeed
from dotenv import load_dotenv

from research.data import bars as bars_mod
from research.data.insider_history import ARCHIVE, activity, purchases
from research.studies.sample_size import (
    FLOOR, OVERLAP_INFLATION, SD_BY_HORIZON, Z_ALPHA_ONE_SIDED, Z_BETA_80_POWER,
    events_required,
)

# --- declared parameters (INSIDER_PREDECLARATION §2, §4, §6, A1) -------------
WINDOW_START = date(2016, 1, 4)        # A1.2 — Alpaca history floor
BARS_START = date(2015, 10, 1)         # warm-up for the 30-session ADDV
BARS_END = date(2026, 9, 1)
FEED = DataFeed.SIP                    # A1.1
ADJUSTMENT = Adjustment.ALL
HORIZON = 21
STAKE = 5_000                          # Phase-3 stake, VISION §9
ADDV_MULTIPLE = 100
ADDV_FLOOR = STAKE * ADDV_MULTIPLE     # $500,000 — §2g
ADDV_SESSIONS = 30
MIN_VALUE = 5_000                      # §2e
MIN_PRICE = 5.0                        # §2h
COMMON = re.compile(r"common|class a|ordinary", re.I)   # §2c
PUBLISHED_EFFECT = 0.82                # Cohen–Malloy–Pomorski, VW, %/month
CLASSIFY_YEARS = 3                     # §2i

N_REQUIRED = events_required(PUBLISHED_EFFECT, SD_BY_HORIZON[HORIZON],
                             floor_pct=FLOOR, overlap_inflation=OVERLAP_INFLATION)

# INSIDER_PREDECLARATION_2: the paper-faithful classification is selected by a
# flag so both studies share every other line of this file. Outputs are
# suffixed so study 1's record is never overwritten.
VARIANT = "all-trades" if "--all-trades" in sys.argv else "purchases"
_SUFFIX = "_v2" if VARIANT == "all-trades" else ""
EVENTS_OUT = os.path.join(ARCHIVE, f"insider_events{_SUFFIX}.csv.gz")
SYMBOLS_OUT = os.path.join(ARCHIVE, "insider_symbols.txt")
GATE_OUT = os.path.join(ARCHIVE, f"insider_gate{_SUFFIX}.txt")


def activity_map(df=None, act=None):
    """owner -> {(year, month)} of qualifying activity.

    Study 1 (§2i): code-P purchases, built from the purchase frame itself.
    Study 2 (PREDECLARATION_2 §1): any open-market purchase OR sale, built
    from the loader's activity table.
    """
    ym = defaultdict(set)
    if act is not None:
        for owner, y, m in zip(act.owner_cik, act.year, act.month):
            ym[str(owner)].add((int(y), int(m)))
    else:
        td = pd.to_datetime(df.trans_date, errors="coerce")
        for owner, y, m in zip(df.owner_cik, td.dt.year, td.dt.month):
            if pd.notna(owner) and pd.notna(y):
                ym[owner].add((int(y), int(m)))
    return ym


def classify_owners(df, ym=None):
    """§2i on every owner.

    Returns a Series aligned to `df`: 'opportunistic' | 'routine' | 'unclassified'.
    An owner is *classified* for a purchase in year Y if `ym` shows activity
    in each of Y-1, Y-2, Y-3; *routine* if that activity includes the same
    calendar month each year; otherwise opportunistic. `ym` defaults to the
    purchases-only map (study 1).
    """
    td = pd.to_datetime(df.trans_date, errors="coerce")
    ym = ym if ym is not None else activity_map(df)
    years = {o: {y for y, _ in s} for o, s in ym.items()}

    out = []
    for owner, y, m in zip(df.owner_cik, td.dt.year, td.dt.month):
        if pd.isna(owner) or pd.isna(y):
            out.append("unclassified")
            continue
        y, m = int(y), int(m)
        prior = range(y - CLASSIFY_YEARS, y)
        if owner not in years or not all(p in years[owner] for p in prior):
            out.append("unclassified")
        elif all((p, m) in ym[owner] for p in prior):
            out.append("routine")
        else:
            out.append("opportunistic")
    return pd.Series(out, index=df.index)


def event_class(classes):
    """A1.6: any opportunistic owner -> opportunistic; all routine -> routine."""
    s = set(classes)
    if "opportunistic" in s:
        return "opportunistic"
    if s == {"routine"}:
        return "routine"
    return "unclassified"


def main():
    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".env"))
    funnel = []

    def step(label, df_, unit="rows"):
        funnel.append((label, len(df_), unit))
        print(f"  {label:<62} {len(df_):>9,} {unit}", file=sys.stderr)
        return df_

    raw = purchases()
    step("code-P acquisition rows, all quarters (loader output)", raw)
    print(f"  classification variant: {VARIANT}", file=sys.stderr)
    ym = activity_map(act=activity()) if VARIANT == "all-trades" else None
    raw["owner_class"] = classify_owners(raw, ym)      # on FULL history, before any cut

    df = step("a. original Form 4 (DOCUMENT_TYPE = 4)", raw[raw.doc_type == "4"])
    df = step("b. code P / acquired (already true by construction)", df)
    df = step("c. common equity by SECURITY_TITLE", df[df.security_title.fillna("").str.contains(COMMON)])
    df = step("   symbol present", df[df.symbol.notna() & (df.symbol != "")])
    df = step("e. transaction value >= $5,000", df[df.value >= MIN_VALUE])
    rel = df.relationship.fillna("")
    df = step("f. Director or Officer (TenPercentOwner-only excluded)",
              df[rel.str.contains("Director") | rel.str.contains("Officer")])
    df = step(f"   filing date >= {WINDOW_START} (A1.2 window)", df[df.filing_date >= WINDOW_START])

    # --- collapse to the event unit: issuer x filing date ---------------------
    ev = (df.groupby(["issuer_cik", "filing_date"])
            .agg(symbol=("symbol", lambda s: s.mode().iat[0]),
                 issuer_name=("issuer_name", "first"),
                 value=("value", "sum"),
                 n_rows=("accession", "size"),
                 n_owners=("owner_cik", "nunique"),
                 cls=("owner_class", event_class))
            .reset_index())
    step("   collapsed to issuer x filing-date EVENTS", ev, "events")

    # --- d. tradable on Alpaca (active + delisted, survivorship-safe) ---------
    universe = set(bars_mod.survivorship_safe_universe())
    ev = step("d. symbol in Alpaca's active+inactive US-equity universe",
              ev[ev.symbol.isin(universe)], "events")

    symbols = sorted(set(ev.symbol) | {"SPY"})
    with open(SYMBOLS_OUT, "w") as f:
        f.write("\n".join(symbols))
    print(f"  fetching bars for {len(symbols):,} symbols {BARS_START} -> {BARS_END} "
          f"({FEED.value}, {ADJUSTMENT.value})", file=sys.stderr)
    bars = bars_mod.fetch(symbols, BARS_START, BARS_END, ADJUSTMENT, feed=FEED,
                          label="insiders")

    cal = sorted(bars.loc[bars.symbol == "SPY", "date"].unique())
    pos = {d: i for i, d in enumerate(cal)}
    by_sym = {s: g.sort_values("date").set_index("date") for s, g in bars.groupby("symbol")}

    # --- g/h. level checks only: ADDV before the filing, entry open ----------
    addv, entry_date, entry_open, entry_idx, why = [], [], [], [], []
    for r in ev.itertuples(index=False):
        g = by_sym.get(r.symbol)
        fd = r.filing_date
        # entry = first calendar session strictly after the filing date
        i = next((k for k, d in enumerate(cal) if d > fd), None)
        if g is None or i is None:
            addv.append(float("nan")); entry_date.append(None); entry_open.append(float("nan"))
            entry_idx.append(-1); why.append("no bars"); continue
        hist = g[g.index < fd].tail(ADDV_SESSIONS)
        a = float((hist.close * hist.volume).mean()) if len(hist) >= ADDV_SESSIONS else float("nan")
        e_date = cal[i]
        op = float(g.open.get(e_date, float("nan")))
        addv.append(a); entry_date.append(e_date); entry_open.append(op); entry_idx.append(i)
        why.append("ok" if a == a and op == op else
                   ("addv history < 30 sessions" if a != a else "no entry bar"))
    ev = ev.assign(addv=addv, entry_date=entry_date, entry_open=entry_open,
                   entry_idx=entry_idx, bar_status=why)

    print("\n  bar availability:", file=sys.stderr)
    for k, v in ev.bar_status.value_counts().items():
        print(f"    {k:<30} {v:>8,}", file=sys.stderr)
    ev = step("   events with an entry bar and 30 sessions of history", ev[ev.bar_status == "ok"], "events")
    ev = step(f"h. entry open >= ${MIN_PRICE:.0f}", ev[ev.entry_open >= MIN_PRICE], "events")
    ev_unfiltered = ev.copy()                       # kept for the §5 FRL comparison
    ev_g = step(f"g. ADDV(30) >= ${ADDV_FLOOR:,} (100 x ${STAKE:,} stake)", ev[ev.addv >= ADDV_FLOOR], "events")

    print("\n  i. owner class, after g:", file=sys.stderr)
    for k, v in ev_g.cls.value_counts().items():
        print(f"    {k:<16} {v:>8,}", file=sys.stderr)
    primary = ev_g[ev_g.cls == "opportunistic"]
    step("i. PRIMARY population: opportunistic, after a-h", primary, "events")

    # --- §6 power gate, before any return ---------------------------------------
    n = len(primary)
    sd_prior = SD_BY_HORIZON[HORIZON] * OVERLAP_INFLATION
    mde = (Z_ALPHA_ONE_SIDED + Z_BETA_80_POWER) * sd_prior / (n ** 0.5) if n else float("inf")
    margin = PUBLISHED_EFFECT - FLOOR
    print(f"\n{'='*78}\nPOWER GATE (§6) — decided before any return is computed  [{VARIANT}]\n{'='*78}")
    print(f"  primary n = {n:,}    required n = {N_REQUIRED:,}")
    print(f"  prior sd (SIGNAL_STUDY 21d x{OVERLAP_INFLATION}) = {sd_prior:.2f}%  ->  MDE = {mde:.3f}%")
    print(f"  published effect - floor = {PUBLISHED_EFFECT:.2f} - {FLOOR:.3f} = {margin:.3f}%")
    verdict = "PROCEED" if n >= N_REQUIRED else "ABANDON — do not compute returns"
    print(f"  {verdict}")

    # --- funnel table and by-year arrival ----------------------------------------
    print(f"\n{'='*78}\nFUNNEL\n{'='*78}")
    for label, count, unit in funnel:
        print(f"  {label:<62} {count:>9,} {unit}")
    print("\n  primary events by filing year:")
    print(primary.groupby(pd.to_datetime(primary.filing_date).dt.year).size().to_string())

    ev_unfiltered.assign(passes_g=ev_unfiltered.addv >= ADDV_FLOOR).to_csv(
        EVENTS_OUT, index=False, compression="gzip")
    print(f"\n  wrote {len(ev_unfiltered):,} events (a-h; g flagged) -> {EVENTS_OUT}")
    print(f"  gate: {verdict}")
    with open(GATE_OUT, "w") as f:
        f.write(f"{verdict}\nn_primary={n}\nn_required={N_REQUIRED}\nmde={mde:.4f}\n")


if __name__ == "__main__":
    main()
