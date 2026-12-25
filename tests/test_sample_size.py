"""The sample-size screen must reproduce a number already in the record.

`docs/SIGNAL_STUDY.md` §3.3 published the events needed for a 1.0%/signal edge at
four horizons. If `events_required` drifts from those, every figure in
`docs/NEXT_THESIS_SCREEN.md` is suspect.
"""

import pytest

from research.studies.sample_size import (
    FLOOR,
    SD_BY_HORIZON,
    Candidate,
    events_required,
    screen,
)

PUBLISHED = {5: 115, 10: 218, 21: 484, 63: 1249}


@pytest.mark.parametrize("horizon,expected", PUBLISHED.items())
def test_reproduces_signal_study_table(horizon, expected):
    n = events_required(1.0, SD_BY_HORIZON[horizon], z_alpha=1.96)
    assert abs(n - expected) <= 1


def test_effect_at_or_below_floor_is_undetectable_at_any_n():
    assert events_required(0.5, 5.0, floor_pct=0.5) is None
    assert events_required(0.4, 5.0, floor_pct=0.5) is None


def test_overlap_inflation_quadruples_n():
    base = events_required(1.0, 5.0)
    inflated = events_required(1.0, 5.0, overlap_inflation=2.0)
    assert inflated == pytest.approx(4 * base, rel=0.01)


def test_decay_never_reduces_required_n():
    c = Candidate("x", effect_pct=1.0, horizon=21, events_per_year=100, source="")
    n_raw, _ = screen(c, decayed=False)
    n_dec, _ = screen(c, decayed=True)
    assert n_raw is not None
    assert n_dec is None or n_dec > n_raw


def test_floor_includes_measured_slippage():
    # 0.121 (Sharpe-0.30) + 0.226 (median round trip, CH-031)
    assert FLOOR == pytest.approx(0.347, abs=1e-9)
