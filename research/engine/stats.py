"""Statistics for signal measurement (STORY_MAP S13.1).

Every estimator here exists because a naive version of it produced a wrong
answer earlier in this project:

- Clustered standard errors, because 42 tickers disclosed by one filer on one
  day are one observation, not 42. Ignoring that inflated a t-stat to 5.60 on
  an effect that was actually 0.09%.
- t-statistics suppressed below MIN_CLUSTERS, because the clustered estimator
  degenerates as cluster count falls — a 3-cluster bucket once produced a
  meaningless t = 75.95.
- Minimum detectable effect reported alongside every point estimate, because
  "no effect found" and "no effect findable" are different claims and this
  project confused them for months.
"""

import math
from collections import defaultdict

# Below this, the between-cluster variance estimate is unstable enough that a
# t-statistic is actively misleading. Report the point estimate, suppress the t.
MIN_CLUSTERS = 20

# Two-sided alpha=0.05, 80% power. z_{0.975} + z_{0.80} = 1.96 + 0.84.
_MDE_Z = 2.80


def clustered_mean(values, clusters):
    """Mean with a cluster-robust standard error.

    Returns (mean, se, n_clusters). `se` is nan when fewer than two clusters
    exist. Clusters are collapsed to their own means and the variance is taken
    across those, so correlated observations inside a cluster cannot
    masquerade as independent draws.
    """
    if not values:
        return float("nan"), float("nan"), 0

    groups = defaultdict(list)
    for v, c in zip(values, clusters):
        groups[c].append(v)

    n = len(values)
    grand = sum(values) / n
    if len(groups) < 2:
        return grand, float("nan"), len(groups)

    num = sum((len(g) * (sum(g) / len(g) - grand)) ** 2 for g in groups.values())
    return grand, math.sqrt(num) / n, len(groups)


def t_stat(mean, se, n_clusters):
    """t, or nan when the cluster count makes it untrustworthy."""
    if n_clusters < MIN_CLUSTERS or not se or math.isnan(se) or se <= 0:
        return float("nan")
    return mean / se


def mde(sd, n, power_z=_MDE_Z):
    """Smallest effect this design could detect at 80% power, two-sided 0.05.

    Report this next to every null. A null with an MDE larger than the effect
    being hunted is not evidence of absence — it is evidence of a design that
    cannot see.
    """
    if n <= 0 or sd <= 0:
        return float("inf")
    return power_z * sd / math.sqrt(n)


def spearman_ic(xs, ys):
    """Rank correlation without scipy (not in the locked stack).

    Pearson on the rank transform, with average ranks for ties.
    """
    if len(xs) < 3:
        return float("nan")

    def rank(vals):
        order = sorted(range(len(vals)), key=lambda i: vals[i])
        ranks = [0.0] * len(vals)
        i = 0
        while i < len(order):
            j = i
            while j + 1 < len(order) and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg = (i + j) / 2.0 + 1.0
            for k in range(i, j + 1):
                ranks[order[k]] = avg
            i = j + 1
        return ranks

    rx, ry = rank(xs), rank(ys)
    n = len(rx)
    mx, my = sum(rx) / n, sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    dy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return num / (dx * dy) if dx and dy else float("nan")


def summarise(values, clusters, label=""):
    """One row of results, honestly labelled."""
    mean, se, ncl = clustered_mean(values, clusters)
    n = len(values)
    sd = (sum((v - mean) ** 2 for v in values) / (n - 1)) ** 0.5 if n > 1 else float("nan")
    return {
        "label": label,
        "n": n,
        "clusters": ncl,
        "mean": mean,
        "se": se,
        "t": t_stat(mean, se, ncl),
        "mde": mde(sd, ncl),          # MDE on the *cluster* count, not the row count
        "hit_rate": sum(1 for v in values if v > 0) / n if n else float("nan"),
    }
