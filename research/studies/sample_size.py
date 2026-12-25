"""Sample-size screen for candidate signal sources — run BEFORE choosing a thesis.

`docs/FINAL_RETROSPECTIVE.md` §7 item 5: *"Size the evidence bar before choosing
the thesis. The detectability bound was computable from published effect sizes
and return variance before any code was written."* This module is that
computation, made reusable so the next thesis is screened the way the first one
should have been.

Produces every figure in `docs/NEXT_THESIS_SCREEN.md`.

**What it computes.** For a candidate signal with a published per-signal excess
return, how many independent signal events a test needs before its lower
confidence bound can clear the floor a strategy must beat to be worth trading —
and how many years that takes at the rate the signal actually arrives.

    n = ((z_alpha + z_beta) * sd_eff / (effect - floor)) ** 2
    sd_eff = sd * overlap_inflation

**Calibration.** With `floor=0`, `overlap_inflation=1`, two-sided alpha and 80%
power this reproduces `docs/SIGNAL_STUDY.md` §3.3 exactly (sd 3.84%, 1.0%/signal
edge -> 115 events). That is the check `tests/test_sample_size.py` runs.

**Choices, stated so they cannot be presented as neutral later:**

- The test is one-sided: VISION §7's replaced bar asked for the *lower* 95%
  bound to clear a floor, so z_alpha = 1.645, z_beta = 0.84 (80% power).
- `floor` = the Sharpe-0.30 per-signal floor CH-031 derived (0.121%) plus the
  median round-trip slippage this account actually paid (0.226%, CH-031). A
  published gross effect has to clear both before it is an edge.
- `overlap_inflation` = 2.0. CH-032 §4 (CONDITIONAL_STUDY) measured that
  collapsing overlapping event windows to non-overlapping blocks roughly doubles
  the SE (1.350% -> 2.693%). Doubling the SE quadruples n. Applied to every
  candidate that holds positions for longer than the gap between its signals.
- `decay` = 0.42, i.e. the effect is haircut 58% — McLean & Pontiff (2016),
  post-publication decline across 97 anomalies. Reported alongside the
  undecayed figure; the decayed figure governs.
- Cross-event sd is taken from `SIGNAL_STUDY.md` §3.3 at the matching horizon
  (3.84% / 5.27% / 7.86% / 12.62% at 5 / 10 / 21 / 63 sessions). Those are
  measured on congressional names, which skew large-cap and high-beta; for a
  microcap universe the true sd is higher and n correspondingly larger. The
  figures here are therefore lower bounds for small-cap candidates.

Read-only. No network, no DB, no production import.

Run:  venv/bin/python -m research.studies.sample_size
"""

from dataclasses import dataclass
from math import ceil

Z_ALPHA_ONE_SIDED = 1.645   # lower 95% bound must clear the floor
Z_BETA_80_POWER = 0.84

SHARPE_FLOOR_PER_SIGNAL = 0.121    # % — CH-031, Sharpe 0.30 at 14.2-day hold, 5 slots
MEASURED_SLIPPAGE_ROUND_TRIP = 0.226  # % — CH-031, median over this account's fills
FLOOR = SHARPE_FLOOR_PER_SIGNAL + MEASURED_SLIPPAGE_ROUND_TRIP

OVERLAP_INFLATION = 2.0     # CH-032 §4: SE 1.350% -> 2.693% on de-overlapping
POST_PUBLICATION_DECAY = 0.42  # McLean & Pontiff 2016: -58% post-publication

# SIGNAL_STUDY.md §3.3 — cross-event sd of SPY-excess return by horizon (sessions)
SD_BY_HORIZON = {5: 3.84, 10: 5.27, 21: 7.86, 63: 12.62}


def events_required(
    effect_pct: float,
    sd_pct: float,
    *,
    floor_pct: float = 0.0,
    overlap_inflation: float = 1.0,
    z_alpha: float = Z_ALPHA_ONE_SIDED,
    z_beta: float = Z_BETA_80_POWER,
) -> int | None:
    """Independent events needed for the lower bound to clear `floor_pct`.

    Returns None when the effect does not exceed the floor — no sample size
    makes an edge that is not there detectable.
    """
    margin = effect_pct - floor_pct
    if margin <= 0:
        return None
    sd_eff = sd_pct * overlap_inflation
    return ceil(((z_alpha + z_beta) * sd_eff / margin) ** 2)


@dataclass(frozen=True)
class Candidate:
    name: str
    effect_pct: float          # published gross excess per signal at `horizon`
    horizon: int               # sessions held
    events_per_year: float     # how often the signal arrives, market-wide
    source: str
    overlapping: bool = True   # do holds outlast the gap between signals?
    retrospective: bool = True  # can the test run on public history today?

    @property
    def sd_pct(self) -> float:
        return SD_BY_HORIZON[self.horizon]


CANDIDATES = [
    Candidate(
        "Congress purchases (CapTrader, for reference)",
        effect_pct=0.0179, horizon=10, events_per_year=243,  # 20.25/mo, CH-032
        source="RISK_RESEARCH §3.6 ~0.9%/yr at 14.2d hold -> 0.0179%/signal",
    ),
    Candidate(
        "Opportunistic insider purchases (Form 4, code P)",
        effect_pct=0.82, horizon=21, events_per_year=8_200,
        source="Cohen/Malloy/Pomorski 2012: 82 bp/mo value-weighted; arrival = "
               "2,051 issuer-filing-day clusters in SEC 2025q4 (code P, >= $5K) x 4, "
               "BEFORE liquidity and opportunistic filters — INSIDER_PREDECLARATION §3",
    ),
    Candidate(
        "  same, equal-weighted (small-cap tilt, upper case)",
        effect_pct=1.80, horizon=21, events_per_year=8_200,
        source="Cohen/Malloy/Pomorski 2012: 180 bp/mo equal-weighted — the "
               "small-cap end FRL 72 (2025) shows does not survive a dollar cap",
    ),
    Candidate(
        "Post-earnings drift, large-cap (Finnhub surprise)",
        effect_pct=0.0, horizon=21, events_per_year=16_000,
        source="Martineau 2022 (CFR 11): non-existent in large stocks since 2006",
    ),
    Candidate(
        "13F cloning (top-quartile funds, quarterly)",
        effect_pct=0.95, horizon=63, events_per_year=4,
        source="Angelini/Iqbal/Jivraj: +3.80%/yr to 2019, declining post-2008; /4 per rebalance",
        overlapping=False,
    ),
    Candidate(
        "S&P 500 index additions",
        effect_pct=0.8, horizon=5, events_per_year=25,
        source="Greenwood & Sammon 2024: <1% in the last decade, from 7.4% in the 1990s",
        overlapping=False,
    ),
    Candidate(
        "10-month SMA trend on SPY (Faber)",
        effect_pct=0.9 / 3.5, horizon=63, events_per_year=3.5,
        source="CXO/Faber: +0.9%/yr vs buy-and-hold 1901-2012; 3-4 round trips/yr; "
               "the published edge is drawdown, not return",
        overlapping=False,
    ),
]


def screen(c: Candidate, *, decayed: bool) -> tuple[int | None, float | None]:
    effect = c.effect_pct * (POST_PUBLICATION_DECAY if decayed else 1.0)
    n = events_required(
        effect, c.sd_pct,
        floor_pct=FLOOR,
        overlap_inflation=OVERLAP_INFLATION if c.overlapping else 1.0,
    )
    years = None if n is None else n / c.events_per_year
    return n, years


def _fmt_n(n: int | None) -> str:
    return "never" if n is None else f"{n:,}"


def _fmt_y(y: float | None) -> str:
    if y is None:
        return "—"
    if y >= 10_000:
        return f"{y:,.0f} yr"
    return f"{y:,.1f} yr" if y >= 1 else f"{y*12:.1f} mo"


def main() -> None:
    print(f"floor to clear: {FLOOR:.3f}%/signal "
          f"(Sharpe-0.30 floor {SHARPE_FLOOR_PER_SIGNAL} + slippage {MEASURED_SLIPPAGE_ROUND_TRIP})")
    print(f"one-sided alpha 0.05, power 0.80, overlap inflation x{OVERLAP_INFLATION}, "
          f"post-publication decay x{POST_PUBLICATION_DECAY}\n")

    print("CALIBRATION against SIGNAL_STUDY §3.3 (two-sided, no floor, no inflation):")
    for h, need in ((5, 115), (10, 218), (21, 484), (63, 1249)):
        n = events_required(1.0, SD_BY_HORIZON[h], z_alpha=1.96)
        print(f"  {h:>2}d  sd {SD_BY_HORIZON[h]:>5.2f}%  1.0%/signal -> {n:>5}  (published {need})")

    hdr = f"\n{'candidate':<52}{'effect':>8}{'sd':>7}{'/yr':>8}{'n raw':>9}{'years':>12}{'n decayed':>11}{'years':>14}"
    print(hdr)
    print("-" * len(hdr))
    for c in CANDIDATES:
        n_raw, y_raw = screen(c, decayed=False)
        n_dec, y_dec = screen(c, decayed=True)
        print(f"{c.name:<52}{c.effect_pct:>7.3f}%{c.sd_pct:>6.2f}%{c.events_per_year:>8,.0f}"
              f"{_fmt_n(n_raw):>9}{_fmt_y(y_raw):>12}{_fmt_n(n_dec):>11}{_fmt_y(y_dec):>14}")
    print("\n'never' = published effect does not clear the floor; no n helps.")
    print("years = n / arrival rate, i.e. time to accrue the sample from a cold start.")
    print("A retrospective study on public history accrues it instantly if the history exists.")


if __name__ == "__main__":
    main()
