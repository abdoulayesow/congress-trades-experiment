"""Robustness checks on the forward-return study.

Two confounds to kill before believing anything in the main output:

1. CLUSTER DEGENERACY. Alan Armstrong's 320 purchases share ONE disclosure date,
   so they are one observation, not 320. The clustered SE goes to zero when a
   bucket has too few clusters, producing meaningless t-stats (the +75.95 in the
   stale bucket). Suppress any t with < MIN_CLUSTERS.

2. COMPOSITION SHIFT. n falls 1016 -> 360 across horizons because recent signals
   have no completed 63d window. The horizon columns are different samples, so
   the apparent decay may be survivorship, not decay. Re-run on the fixed cohort
   of signals that have ALL horizons priced.
"""

import math
import os
from collections import defaultdict

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

HORIZONS = [5, 10, 21, 63]
MIN_CLUSTERS = 20

df = pd.read_csv(f"{HERE}/study_rows.csv")


def clustered(vals, clusters):
    g = defaultdict(list)
    for v, c in zip(vals, clusters):
        g[c].append(v)
    n = len(vals)
    if n == 0 or len(g) < 2:
        return float("nan"), len(g)
    grand = sum(vals) / n
    num = sum((len(v) * (sum(v) / len(v) - grand)) ** 2 for v in g.values())
    se = math.sqrt(num) / n
    return se, len(g)


def line(sub, h, tag="disc"):
    col = f"{tag}_x{h}"
    if col not in sub:
        return None
    v = sub[col].dropna()
    if len(v) < 5:
        return None
    vals = list(v)
    mean = sum(vals) / len(vals)
    se, ncl = clustered(vals, list(sub.loc[v.index, "disc_date"]))
    t = mean / se if se and se > 0 and not math.isnan(se) else float("nan")
    shown = f"{t:>8.2f}" if ncl >= MIN_CLUSTERS and not math.isnan(t) else f"{'n/a':>8}"
    hit = 100 * sum(1 for x in vals if x > 0) / len(vals)
    return (f"{h:>6} {len(vals):>5} {100*mean:>8.2f}% {100*v.median():>7.2f}% "
            f"{hit:>5.1f}% {shown} {ncl:>8}")


def block(sub, label, tag="disc"):
    print(f"--- {label}  (n={len(sub)}) ---")
    print(f"{'horiz':>6} {'n':>5} {'mean_exc':>9} {'median':>8} {'hit%':>6} "
          f"{'clust_t':>8} {'clusters':>8}")
    for h in HORIZONS:
        out = line(sub, h, tag)
        if out:
            print(out)
    print()


print("=" * 74)
print("R1. HOW MUCH OF THE SAMPLE IS ONE FILER ON ONE DAY?")
print("=" * 74)
top = df.groupby(["filer", "disc_date"]).size().sort_values(ascending=False)
print("largest (filer, disclosure_date) blocks:")
for (f, d), n in top.head(5).items():
    print(f"  {f[:28]:28s} {d}  n={n:4d}  ({100*n/len(df):.1f}% of sample)")
print()

print("=" * 74)
print("R2. FULL SAMPLE vs ARMSTRONG-EXCLUDED  (disclosure clock)")
print("=" * 74)
block(df, "all purchases")
block(df[df.filer != "Alan Armstrong"], "ex-Armstrong")

print("=" * 74)
print("R3. ONE VOTE PER (FILER, DISCLOSURE DATE) -- equal-weight block means")
print("    Collapses each filing event to a single observation.")
print("=" * 74)
for h in HORIZONS:
    col = f"disc_x{h}"
    sub = df[["filer", "disc_date", col]].dropna()
    if len(sub) < 5:
        continue
    blocks = sub.groupby(["filer", "disc_date"])[col].mean()
    if len(blocks) < 2:
        continue
    m, sd = blocks.mean(), blocks.std()
    se = sd / math.sqrt(len(blocks))
    print(f"  h={h:>2}  events={len(blocks):>3}  mean_exc={100*m:>7.2f}%  "
          f"median={100*blocks.median():>7.2f}%  hit={100*(blocks>0).mean():>5.1f}%  "
          f"t={m/se if se else float('nan'):>6.2f}")
print()

print("=" * 74)
print("R4. FIXED COHORT -- only signals priced at EVERY horizon")
print("    Removes the survivorship shift across horizon columns.")
print("=" * 74)
cols = [f"disc_x{h}" for h in HORIZONS]
cohort = df.dropna(subset=cols)
block(cohort, "complete-window cohort")
block(cohort[cohort.filer != "Alan Armstrong"], "complete-window, ex-Armstrong")

print("=" * 74)
print("R5. THE FRESHNESS QUESTION, restated on the fixed cohort")
print("    Does a SHORT disclosure lag predict a better forward return?")
print("=" * 74)
for lo, hi, name in [(0, 14, "<=14d"), (15, 30, "15-30d"),
                     (31, 60, "31-60d"), (61, 400, ">60d")]:
    sub = cohort[(cohort.lag >= lo) & (cohort.lag <= hi)]
    if len(sub) >= 5:
        block(sub, f"lag {name}")

print("=" * 74)
print("R6. CORRELATION: disclosure lag vs 21d excess (fixed cohort)")
print("=" * 74)
cc = cohort[["lag", "disc_x21"]].dropna()
# Rank correlation without scipy: pearson on the rank transform.
rank_r = cc.lag.rank().corr(cc.disc_x21.rank())
print(f"  n={len(cc)}  pearson r={cc.lag.corr(cc.disc_x21):.4f}  "
      f"rank r={rank_r:.4f}")
print("  (a real freshness effect would show a clearly negative correlation)")
print()

print("=" * 74)
print("R7. POWER -- what effect size could this design EVER detect?")
print("    Uses the observed cross-event dispersion, one vote per filing event.")
print("=" * 74)
for h in HORIZONS:
    col = f"disc_x{h}"
    sub = df[["filer", "disc_date", col]].dropna()
    if len(sub) < 5:
        continue
    blocks = sub.groupby(["filer", "disc_date"])[col].mean()
    sd = blocks.std()
    n = len(blocks)
    # Two-sided a=0.05, 80% power => need ~2.8 * sd / sqrt(n)
    mde = 2.8 * sd / math.sqrt(n)
    print(f"  h={h:>2}  events={n:>3}  sd_across_events={100*sd:>5.2f}%  "
          f"min detectable effect={100*mde:>5.2f}%/signal")
print()
print("  Events needed to detect a 1.0%/signal edge, by horizon:")
for h in HORIZONS:
    col = f"disc_x{h}"
    sub = df[["filer", "disc_date", col]].dropna()
    if len(sub) < 5:
        continue
    blocks = sub.groupby(["filer", "disc_date"])[col].mean()
    need = (2.8 * blocks.std() / 0.01) ** 2
    print(f"    h={h:>2}: {need:>10,.0f} filing events")
