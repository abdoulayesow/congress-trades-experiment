"""Point-in-time bar fetching for the research harness (S13.1).

Two deliberate departures from `data/market.py`, both of which are live
defects there rather than stylistic choices:

1. **SIP, not IEX.** The live feed requests `DataFeed.IEX`, which carries
   3-4% of consolidated volume. Any volume ratio computed on it is a ratio of
   a 3% sample to a 3% sample, and any indicator is computed on a thin tape.
2. **Explicit adjustment.** The live request passes no `adjustment=`, so
   Alpaca returns RAW. A 10:1 split then prints as a -90% day, which corrupts
   RSI-14 for ~14 sessions and forces `price > SMA-50` false for ~50 sessions
   — systematically rejecting exactly the names that just split.

Here the two series are fetched separately and used for different purposes:
SPLIT-adjusted for indicators (a contemporaneous trader saw split adjustment
but not future dividends), ALL-adjusted for return measurement (total return
vs a total-return benchmark).
"""

import hashlib
import os
import re
import sys

import pandas as pd
from alpaca.data.enums import Adjustment, DataFeed
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.timeframe import TimeFrame
from alpaca.trading.client import TradingClient
from alpaca.trading.requests import GetAssetsRequest
from alpaca.trading.enums import AssetStatus, AssetClass

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
_INVALID = re.compile(r"invalid symbol: ([^\"}\s]+)")
_CHUNK = 100


def _data_client():
    return StockHistoricalDataClient(
        api_key=os.environ["ALPACA_API_KEY"],
        secret_key=os.environ["ALPACA_SECRET_KEY"],
    )


def survivorship_safe_universe(limit=None):
    """Active AND delisted US equities.

    Excluding delisted names is the single largest methodological error
    available to a retail backtest: it silently conditions the sample on
    having survived, which is correlated with having gone up.
    """
    tc = TradingClient(os.environ["ALPACA_API_KEY"], os.environ["ALPACA_SECRET_KEY"],
                       paper=True)
    out = []
    for status in (AssetStatus.ACTIVE, AssetStatus.INACTIVE):
        assets = tc.get_all_assets(
            GetAssetsRequest(status=status, asset_class=AssetClass.US_EQUITY)
        )
        out.extend(
            a.symbol for a in assets
            if a.tradable or status == AssetStatus.INACTIVE
        )
    uniq = sorted(set(out))
    return uniq[:limit] if limit else uniq


def cache_path(symbols, start, end, adjustment, feed, label=""):
    """The cache file for exactly this request, and no other.

    Keyed on the FULL request — sorted symbol set, start, end, adjustment and
    feed — not on `label` alone. The label-only key was the "third occurrence"
    defect the CH-032 addendum ordered fixed at harness level: a study could
    silently reuse a previous run's symbols after its universe changed, and
    three call sites had grown their own hash-in-the-label workarounds.
    `label` is kept for human readability only; it cannot cause a collision.
    """
    key = hashlib.sha256("|".join([
        ",".join(sorted(set(symbols))), str(start), str(end),
        adjustment.value, feed.value,
    ]).encode()).hexdigest()[:12]
    stem = f"bars_{label}_{key}" if label else f"bars_{key}"
    return os.path.join(CACHE, stem + ".csv.gz")


def fetch(symbols, start, end, adjustment, feed=DataFeed.SIP, label=""):
    """Daily OHLCV. Drops symbols the API rejects, one at a time.

    One bad symbol rejects an entire batch, so offenders are removed and the
    batch retried rather than losing 99 good symbols to 1 bad one.
    """
    # gzipped CSV, not parquet: pyarrow is not in the locked stack and a
    # research cache does not justify a new dependency.
    cache_file = cache_path(symbols, start, end, adjustment, feed, label)
    if os.path.exists(cache_file):
        print(f"  [cache] {cache_file}", file=sys.stderr)
        cached = pd.read_csv(cache_file)
        # A CSV round-trip turns date objects into strings. Normalising here
        # keeps cached and freshly-fetched frames type-identical, so a study
        # cannot behave differently on its second run than on its first.
        cached["date"] = pd.to_datetime(cached["date"]).dt.date
        return cached

    os.makedirs(CACHE, exist_ok=True)
    client = _data_client()
    frames = []

    for i in range(0, len(symbols), _CHUNK):
        batch = list(symbols[i:i + _CHUNK])
        while batch:
            try:
                df = client.get_stock_bars(
                    StockBarsRequest(
                        symbol_or_symbols=batch, timeframe=TimeFrame.Day,
                        start=start, end=end, adjustment=adjustment, feed=feed,
                    )
                ).df
                if df is not None and not df.empty:
                    frames.append(
                        df.reset_index()[
                            ["symbol", "timestamp", "open", "high", "low",
                             "close", "volume"]
                        ]
                    )
                break
            except Exception as e:
                m = _INVALID.search(str(e))
                if not m or m.group(1) not in batch:
                    print(f"  batch {i // _CHUNK} failed: {str(e)[:90]}", file=sys.stderr)
                    break
                batch = [s for s in batch if s != m.group(1)]
        print(f"  batch {i // _CHUNK + 1}/{-(-len(symbols) // _CHUNK)}", file=sys.stderr)

    bars = pd.concat(frames, ignore_index=True)
    bars["date"] = pd.to_datetime(bars["timestamp"], utc=True).dt.date
    bars = bars.drop(columns=["timestamp"]).drop_duplicates(["symbol", "date"])
    bars.to_csv(cache_file, index=False, compression='gzip')
    print(f"  wrote {len(bars):,} rows / {bars.symbol.nunique()} symbols",
          file=sys.stderr)
    return bars
