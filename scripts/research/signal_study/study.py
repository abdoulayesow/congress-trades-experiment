"""Forward-return study over the full signals table.

Question: does a congressional purchase disclosure carry any forward edge --
and does the answer differ depending on which clock you measure from
(transaction_date, which we cannot trade, vs disclosure_date, which we can)?

Read-only. Consumes bars_adj.csv from fetch_bars.py.

Statistical note: signals are heavily clustered -- one filer dumps 42 tickers on
one disclosure date. Treating those as 42 independent observations inflates the
t-stat by ~sqrt(42). Every headline number below is reported with a
disclosure-date-clustered standard error alongside the naive one.
"""

import math
import os
import sqlite3
from collections import defaultdict

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

HORIZONS = [5, 10, 21, 63]
BENCH = "SPY"

bars = pd.read_csv(f"{HERE}/bars_adj.csv", parse_dates=["date"])
bars["date"] = bars["date"].dt.date
px = {(r.symbol, r.date): r.close for r in bars.itertuples()}
have = set(bars.symbol.unique())

cal = sorted(bars.loc[bars.symbol == BENCH, "date"].unique())
cal_pos = {d: i for i, d in enumerate(cal)}


def next_session(d):
    """First trading day strictly after d (the earliest actionable entry)."""
    for i, t in enumerate(cal):
        if t > d:
            return i
    return None


def fwd(sym, i0, h):
    """Return of sym from cal[i0] to cal[i0+h], or None if unpriced."""
    if i0 is None or i0 + h >= len(cal):
        return None
    p0, p1 = px.get((sym, cal[i0])), px.get((sym, cal[i0 + h]))
    if p0 is None or p1 is None or p0 <= 0:
        return None
    return p1 / p0 - 1.0


conn = sqlite3.connect(f"{REPO}/captrader.db")
conn.row_factory = sqlite3.Row
sigs = list(conn.execute("""
    SELECT ticker, politician_name, transaction_date, disclosure_date,
           amount_range, convergence_count
    FROM signals
    WHERE transaction_type = 'Purchase'
      AND ticker IS NOT NULL AND transaction_date IS NOT NULL
      AND disclosure_date IS NOT NULL
"""))

rows, dropped = [], defaultdict(int)
for s in sigs:
    t = s["ticker"]
    if t not in have:
        dropped["no price data"] += 1
        continue
    td = pd.Timestamp(s["transaction_date"]).date()
    dd = pd.Timestamp(s["disclosure_date"]).date()
    i_txn, i_disc = next_session(td), next_session(dd)
    rec = {
        "ticker": t, "filer": s["politician_name"],
        "txn_date": td, "disc_date": dd,
        "lag": (dd - td).days,
        "amount": s["amount_range"], "conv": s["convergence_count"],
    }
    ok = False
    for h in HORIZONS:
        for tag, i0 in (("txn", i_txn), ("disc", i_disc)):
            r, b = fwd(t, i0, h), fwd(BENCH, i0, h)
            if r is not None and b is not None:
                rec[f"{tag}_x{h}"] = r - b
                rec[f"{tag}_r{h}"] = r
                ok = True
    # What the disclosure lag consumes: txn-entry -> disc-entry, excess of SPY.
    if i_txn is not None and i_disc is not None and i_disc > i_txn:
        gap = i_disc - i_txn
        r, b = fwd(t, i_txn, gap), fwd(BENCH, i_txn, gap)
        if r is not None and b is not None:
            rec["consumed"] = r - b
    if ok:
        rows.append(rec)
    else:
        dropped["window past end of data"] += 1

df = pd.DataFrame(rows)
print(f"signals analysed: {len(df):,} of {len(sigs):,} purchases")
for k, v in dropped.items():
    print(f"  dropped ({k}): {v}")
print()


def clustered_se(vals, clusters):
    """SE of the mean, clustering by disclosure date.

    Each cluster contributes its own mean; the variance is taken across cluster
    means, weighted by size. This is what stops 42 tickers filed on one day from
    masquerading as 42 independent draws.
    """
    g = defaultdict(list)
    for v, c in zip(vals, clusters):
        g[c].append(v)
    n = len(vals)
    if n == 0 or len(g) < 2:
        return float("nan"), len(g)
    grand = sum(vals) / n
    num = sum((len(v) * (sum(v) / len(v) - grand)) ** 2 for v in g.values())
    return math.sqrt(num) / n, len(g)


def report(sub, label, tag="disc"):
    if len(sub) == 0:
        return
    print(f"--- {label}  (n={len(sub)}) ---")
    print(f"{'horiz':>6} {'n':>5} {'mean_exc':>9} {'median':>8} {'hit%':>6} "
          f"{'naive_t':>8} {'clust_t':>8} {'clusters':>9}")
    for h in HORIZONS:
        col = f"{tag}_x{h}"
        if col not in sub:
            continue
        v = sub[col].dropna()
        if len(v) < 5:
            continue
        vals = list(v)
        mean = sum(vals) / len(vals)
        sd = pd.Series(vals).std()
        naive_se = sd / math.sqrt(len(vals))
        cse, ncl = clustered_se(vals, list(sub.loc[v.index, "disc_date"]))
        hit = 100 * sum(1 for x in vals if x > 0) / len(vals)
        nt = mean / naive_se if naive_se else float("nan")
        ct = mean / cse if cse and not math.isnan(cse) else float("nan")
        print(f"{h:>6} {len(vals):>5} {100*mean:>8.2f}% {100*v.median():>7.2f}% "
              f"{hit:>5.1f}% {nt:>8.2f} {ct:>8.2f} {ncl:>9}")
    print()


print("=" * 78)
print("A. FULL SAMPLE -- excess vs SPY, entry = first session after DISCLOSURE")
print("   (this is the only clock the bot can actually trade)")
print("=" * 78)
report(df, "all purchases", "disc")

print("=" * 78)
print("B. SAME SIGNALS, entry = first session after TRANSACTION (untradeable)")
print("   If the edge lives here but not in A, the edge is eaten by the lag.")
print("=" * 78)
report(df, "all purchases", "txn")

print("=" * 78)
print("C. WHAT THE DISCLOSURE LAG CONSUMES (txn entry -> disc entry, vs SPY)")
print("=" * 78)
c = df["consumed"].dropna()
print(f"n={len(c)}  mean={100*c.mean():.2f}%  median={100*c.median():.2f}%  "
      f"share positive={100*(c>0).mean():.1f}%")
print()

print("=" * 78)
print("D. BY DISCLOSURE LAG BUCKET (disclosure clock, 21d horizon)")
print("=" * 78)
for lo, hi, name in [(0, 14, "<=14d (fresh)"), (15, 30, "15-30d"),
                     (31, 60, "31-60d"), (61, 200, ">60d (stale)")]:
    report(df[(df.lag >= lo) & (df.lag <= hi)], f"lag {name}", "disc")

print("=" * 78)
print("E. BY FILER (disclosure clock) -- top filers by volume")
print("=" * 78)
for filer, n in df.filer.value_counts().head(6).items():
    report(df[df.filer == filer], f"{filer} ({n})", "disc")

print("=" * 78)
print("F. BY POSITION SIZE (disclosure clock)")
print("=" * 78)
small = df[df.amount == "$1,001 - $15,000"]
big = df[df.amount != "$1,001 - $15,000"]
report(small, "smallest bucket $1k-15k", "disc")
report(big, "larger than $15k", "disc")

print("=" * 78)
print("G. BY CONVERGENCE (multiple filers, same ticker)")
print("=" * 78)
report(df[df.conv <= 1], "convergence <=1", "disc")
report(df[df.conv >= 2], "convergence >=2", "disc")

df.to_csv(f"{HERE}/study_rows.csv", index=False)
print(f"per-signal rows -> {HERE}/study_rows.csv")
