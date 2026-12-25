"""Alpaca market data fetch and earnings proximity check.

Daily price bars via Alpaca; earnings calendar via Finnhub with a 24h
SQLite cache so repeat lookups within the cache window skip the network.
"""

import logging
import os
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests
from alpaca.data.enums import DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame

from core.models import EarningsOutcome
from data.database import (
    EARNINGS_CACHE_MISS,
    get_cached_earnings,
    set_cached_earnings,
)

logger = logging.getLogger("captrader")

FINNHUB_EARNINGS_URL = "https://finnhub.io/api/v1/calendar/earnings"
FINNHUB_LOOKAHEAD_DAYS = 90

_alpaca_data_client: StockHistoricalDataClient | None = None


def _get_alpaca_data_client() -> StockHistoricalDataClient:
    """Get or create the Alpaca StockHistoricalDataClient (lazy singleton)."""
    global _alpaca_data_client
    if _alpaca_data_client is None:
        _alpaca_data_client = StockHistoricalDataClient(
            api_key=os.environ.get("ALPACA_API_KEY", ""),
            secret_key=os.environ.get("ALPACA_SECRET_KEY", ""),
        )
    return _alpaca_data_client


def fetch_historical_bars(ticker: str, days: int = 200) -> pd.DataFrame | None:
    """Fetch daily bars for a ticker from Alpaca Market Data API (S3.1).

    Returns a DataFrame with columns: open, high, low, close, volume.
    Returns None on API error (logs warning, never raises).
    """
    try:
        client = _get_alpaca_data_client()
        end = datetime.now(timezone.utc)
        # Request extra calendar days to account for weekends/holidays
        start = end - timedelta(days=int(days * 1.5))

        request = StockBarsRequest(
            symbol_or_symbols=ticker,
            timeframe=TimeFrame.Day,
            start=start,
            end=end,
            feed=DataFeed.IEX,
        )
        bars = client.get_stock_bars(request)
        bar_list = bars[ticker]

        if not bar_list:
            logger.warning("No bars returned for %s", ticker)
            return None

        data = []
        for bar in bar_list:
            data.append({
                "open": bar.open,
                "high": bar.high,
                "low": bar.low,
                "close": bar.close,
                "volume": bar.volume,
                "timestamp": bar.timestamp,
            })

        df = pd.DataFrame(data)
        df = df.set_index("timestamp").sort_index()
        logger.info("Fetched %d daily bars for %s", len(df), ticker)
        return df

    except Exception as e:
        logger.warning("Alpaca market data error for %s: %s", ticker, e)
        return None


def _fetch_earnings_from_finnhub(ticker: str) -> str | None:
    """Fetch next upcoming earnings date from Finnhub.

    Returns YYYY-MM-DD for the earliest upcoming earnings within the
    lookahead window, or None if Finnhub confirms none scheduled.
    Raises on missing API key or any HTTP/parse error.
    """
    api_key = os.environ.get("FINNHUB_API_KEY", "")
    if not api_key:
        raise RuntimeError("FINNHUB_API_KEY not set")

    today = datetime.now().date()
    horizon_end = today + timedelta(days=FINNHUB_LOOKAHEAD_DAYS)

    response = requests.get(
        FINNHUB_EARNINGS_URL,
        params={
            "from": today.isoformat(),
            "to": horizon_end.isoformat(),
            "symbol": ticker,
            "token": api_key,
        },
        timeout=15,
    )
    response.raise_for_status()
    events = response.json().get("earningsCalendar", []) or []

    future_dates = []
    for event in events:
        date_str = event.get("date")
        if not date_str:
            continue
        try:
            event_date = datetime.strptime(date_str, "%Y-%m-%d").date()
        except ValueError:
            continue
        if event_date >= today:
            future_dates.append(date_str)

    return min(future_dates) if future_dates else None


def check_earnings_proximity(
    ticker: str,
    blackout_days: int = 5,
) -> tuple[EarningsOutcome, str | None]:
    """Cache-first earnings proximity check.

    The window is measured in CALENDAR days. STORY_MAP S3.6 and config.yaml
    both say "trading days", so the shipped blackout is roughly 3 trading days
    rather than the specified 5 — narrower than the document, i.e. erring open.
    V1 does not change the number; it stops the code from mislabelling it.
    Widening to a hold-covering window is CH-0NN (V3) and moves the config
    hash, so it cannot ride along here.

    Returns (outcome, date_str). Every outcome except OUTSIDE fails the filter
    closed; see EarningsOutcome for why they are no longer collapsed.
    """
    if blackout_days >= FINNHUB_LOOKAHEAD_DAYS:
        # A window wider than the lookahead silently reads a truncated horizon
        # and reports "nothing scheduled" for prints it simply never asked
        # about — a fail-OPEN dressed as a fail-closed.
        raise ValueError(
            f"blackout_days={blackout_days} must be less than "
            f"FINNHUB_LOOKAHEAD_DAYS={FINNHUB_LOOKAHEAD_DAYS}"
        )

    cached = get_cached_earnings(ticker)

    if cached is EARNINGS_CACHE_MISS:
        try:
            earnings_date_str = _fetch_earnings_from_finnhub(ticker)
        except Exception as e:
            logger.warning("Earnings fetch failed for %s: %s", ticker, e)
            return EarningsOutcome.UNKNOWN, None
        set_cached_earnings(ticker, earnings_date_str)
    else:
        earnings_date_str = cached

    if earnings_date_str is None:
        logger.debug("No upcoming earnings for %s", ticker)
        return EarningsOutcome.NONE_SCHEDULED, None

    try:
        earnings_date = datetime.strptime(earnings_date_str, "%Y-%m-%d").date()
    except ValueError:
        logger.warning(
            "Unparseable cached earnings date %s for %s", earnings_date_str, ticker,
        )
        return EarningsOutcome.UNKNOWN, None

    days_until = (earnings_date - datetime.now().date()).days
    if days_until < 0:
        # Cached date has gone stale — we know a print happened, not when the
        # next one is. Treat as unknown, not as "none scheduled".
        return EarningsOutcome.UNKNOWN, earnings_date_str

    if days_until <= blackout_days:
        logger.info(
            "Earnings blackout: %s reports on %s (%d calendar days away, blackout=%d)",
            ticker, earnings_date_str, days_until, blackout_days,
        )
        return EarningsOutcome.WITHIN, earnings_date_str

    logger.debug(
        "Earnings for %s on %s (%d calendar days away, outside blackout)",
        ticker, earnings_date_str, days_until,
    )
    return EarningsOutcome.OUTSIDE, earnings_date_str
