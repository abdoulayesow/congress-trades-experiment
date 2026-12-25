"""CH-031 item 8 — a filter's verdict must not depend on WHEN it is asked.

The Developer lens named this the durable deliverable of the CH-031 review:

    "No test in the suite asserts a filter's invariance to when it is asked.
    That one property, tested once per filter, would have caught volume,
    earnings *and* the freshness clock. It is the only item that reduces the
    rate at which this defect class is produced."

The property under test, stated once: **holding the underlying market and
disclosure data constant, a filter must return the same verdict regardless of
the moment it is evaluated.** Where a filter legitimately depends on the
calendar (earnings proximity, disclosure age), the dependency must be on the
*date* alone — never on the time of day, the cache's warmth, or how many times
it has been called.

Scope, per the item's written wording: this covers the deterministic filters.
It does not cover the Claude layer, whose decisions cannot be reconstructed.
"""

from datetime import date, timedelta
from unittest.mock import patch

import pandas as pd
import pytest

from core.config import CongressConfig, TechnicalConfig
from core.models import CongressSignal, EarningsOutcome
from data.market import check_earnings_proximity
from strategy.screener import filter_signals
from strategy.technical import (
    calculate_indicators,
    check_atr,
    check_rsi,
    check_trend,
    check_volume,
)

SESSIONS = 60
BASE_VOLUME = 1_000_000.0


def _bars(last_bar_volume: float) -> pd.DataFrame:
    """Sixty sessions of flat-ish uptrend, with the final bar's volume settable.

    Only the last bar's *volume* varies between calls, so any verdict that
    changes is attributable to bar completeness and nothing else.
    """
    closes = [100.0 + i * 0.5 for i in range(SESSIONS)]
    return pd.DataFrame(
        {
            "open": closes,
            "high": [c + 1.0 for c in closes],
            "low": [c - 1.0 for c in closes],
            "close": closes,
            "volume": [BASE_VOLUME] * (SESSIONS - 1) + [last_bar_volume],
        },
        index=pd.date_range("2026-01-01", periods=SESSIONS, freq="D"),
    )


# The same session, asked at two different moments:
#   09:35 ET — five minutes of tape have printed
#   16:00 ET — the session has closed and the bar is whole
PARTIAL_BAR = _bars(BASE_VOLUME * 0.02)
COMPLETE_BAR = _bars(BASE_VOLUME)


def _snapshot(df: pd.DataFrame) -> object:
    return calculate_indicators(df, "TEST", TechnicalConfig())


@pytest.mark.parametrize(
    "check, name",
    [
        (lambda s, c: check_trend(s, 1, c), "trend"),
        (lambda s, c: check_rsi(s, 1, c), "rsi"),
        (lambda s, c: check_atr(s, 1), "atr"),
    ],
)
def test_price_derived_filters_are_invariant_to_bar_completeness(check, name):
    """Trend, RSI and ATR must not flip on an in-progress bar.

    A partial-bar *close* is a valid price estimate, so these read the same
    number either way. CH-030's paired verdict-flip analysis measured exactly
    this: trend 0%, ATR 0%, RSI 3.4% (the RSI residual is genuine intraday
    price movement, which this fixture holds constant).
    """
    config = TechnicalConfig()
    partial = check(_snapshot(PARTIAL_BAR), config)
    complete = check(_snapshot(COMPLETE_BAR), config)

    assert partial.passed == complete.passed, (
        f"{name} flipped between an in-progress and a completed bar"
    )


@pytest.mark.xfail(
    strict=True,
    reason=(
        "KNOWN DEFECT, gated behind CH-030 (parked until 2026-09-07). "
        "data/market.py:52 requests bars with end=datetime.now(), so the last "
        "row is the in-progress daily bar, and strategy/technical.py divides "
        "that partial volume by a 20-day *daily* average. At 09:35 ET the "
        "numerator is five minutes of tape. strict=True so this fails loudly "
        "the moment CH-030 ships and the marker must be removed."
    ),
)
def test_volume_filter_is_invariant_to_bar_completeness():
    """Volume is the one filter whose verdict is decided by the clock.

    This is the defect CH-030 exists to fix, pinned as an executable
    assertion rather than a paragraph in a ledger.
    """
    config = TechnicalConfig()
    partial = check_volume(_snapshot(PARTIAL_BAR), 1, config)
    complete = check_volume(_snapshot(COMPLETE_BAR), 1, config)

    assert partial.passed == complete.passed, (
        "volume verdict depends on what time of day it is asked"
    )


def test_volume_defect_is_directional_not_noise():
    """Characterisation: the partial bar fails and the complete bar passes.

    Guards the *direction* of the defect. CH-030 measured 117 AM-fail/PM-pass
    flips against 19 the other way (6.2:1) — the signature of a monotonic
    time-of-day artifact rather than symmetric noise. If this ever inverts,
    the diagnosis in CH-030 no longer describes the code.
    """
    config = TechnicalConfig()
    assert check_volume(_snapshot(PARTIAL_BAR), 1, config).passed is False
    assert check_volume(_snapshot(COMPLETE_BAR), 1, config).passed is True


# --------------------------------------------------------------------------
# Earnings — the verdict must not depend on whether the cache happens to be warm
# --------------------------------------------------------------------------


def test_earnings_outcome_is_invariant_to_cache_warmth(tmp_db):
    """Cold call (fetch) and warm call (cache hit) must agree.

    check_earnings_proximity is cache-first with a 24h TTL, so the same ticker
    asked twice inside one day takes two different code paths. If those paths
    can disagree, the filter's verdict depends on call ordering — a "when it is
    asked" dependency wearing a different hat.
    """
    earnings = (date.today() + timedelta(days=20)).isoformat()

    with patch(
        "data.market._fetch_earnings_from_finnhub", return_value=earnings
    ) as fetch:
        cold_outcome, cold_date = check_earnings_proximity("TEST", blackout_days=5)
        assert fetch.call_count == 1, "expected the first call to be a cache miss"

        warm_outcome, warm_date = check_earnings_proximity("TEST", blackout_days=5)
        assert fetch.call_count == 1, "expected the second call to be served warm"

    assert cold_outcome == warm_outcome, (
        f"earnings outcome changed with cache warmth: {cold_outcome} -> {warm_outcome}"
    )
    assert cold_date == warm_date


def test_earnings_outcome_is_invariant_to_repeat_evaluation(tmp_db):
    """Calling the filter N times must not drift. Guards against hidden state."""
    earnings = (date.today() + timedelta(days=2)).isoformat()

    with patch("data.market._fetch_earnings_from_finnhub", return_value=earnings):
        outcomes = [
            check_earnings_proximity("TEST", blackout_days=5)[0] for _ in range(5)
        ]

    assert len(set(outcomes)) == 1, f"outcome drifted across repeats: {outcomes}"
    assert outcomes[0] is EarningsOutcome.WITHIN, (
        "a print 2 days out must land inside the 5-day blackout"
    )


# --------------------------------------------------------------------------
# Freshness — depends on the calendar date, and on nothing else
# --------------------------------------------------------------------------


def _signal(disclosure: str, transaction: str) -> CongressSignal:
    return CongressSignal(
        ticker="TEST",
        politician_name="Test Filer",
        transaction_type="Purchase",
        amount_range="$1,001 - $15,000",
        transaction_date=transaction,
        disclosure_date=disclosure,
    )


def test_freshness_is_invariant_to_repeat_evaluation():
    """Same signals, same `today`, called twice — identical admitted set."""
    config = CongressConfig()
    today = date(2026, 8, 17)
    signals = [
        _signal("2026-08-15", "2026-04-01"),
        _signal("2026-06-01", "2026-05-01"),
    ]

    first = filter_signals(signals, config, today=today)
    second = filter_signals(signals, config, today=today)

    assert [s.ticker for s in first] == [s.ticker for s in second]
    assert len(first) == 1, "expected exactly the fresh signal to be admitted"


def test_freshness_changes_only_when_the_calendar_date_changes():
    """The gate moves on the date boundary and nowhere else.

    A signal one day inside the window must be admitted, and the *same* signal
    evaluated one day later — with nothing else changed — must be rejected.
    This is the legitimate calendar dependency; anything finer-grained than a
    date would be the defect.
    """
    config = CongressConfig()
    max_age = config.max_disclosure_age_days
    disclosed = date(2026, 8, 1)
    signal = [_signal(disclosed.isoformat(), "2026-07-01")]

    last_fresh_day = disclosed + timedelta(days=max_age)
    assert filter_signals(signal, config, today=last_fresh_day), (
        f"signal disclosed exactly {max_age} days ago should still be admitted"
    )
    assert not filter_signals(signal, config, today=last_fresh_day + timedelta(days=1)), (
        f"signal disclosed {max_age + 1} days ago should be rejected"
    )
