"""Bulk-fetch daily bars for every ticker in the signals table + SPY.

Read-only. Caches to bars.csv in the scratchpad so the analysis can be re-run
without re-hitting Alpaca.
"""

import os
import re
import sqlite3
import sys

import pandas as pd
from alpaca.data.historical import StockHistoricalDataClient
from alpaca.data.requests import StockBarsRequest
from alpaca.data.enums import Adjustment
from alpaca.data.timeframe import TimeFrame
from dotenv import load_dotenv

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))

load_dotenv(f"{REPO}/.env")
OUT = HERE + "/bars_adj.csv"

START = pd.Timestamp("2025-05-01", tz="UTC")
END = pd.Timestamp("2026-08-01", tz="UTC")
CHUNK = 100

conn = sqlite3.connect(f"{REPO}/captrader.db")
tickers = sorted(
    r[0] for r in conn.execute(
        "SELECT DISTINCT ticker FROM signals WHERE ticker IS NOT NULL AND ticker != ''"
    )
)
symbols = sorted(set(tickers) | {"SPY"})
print(f"{len(symbols)} symbols to fetch", file=sys.stderr)

client = StockHistoricalDataClient(
    api_key=os.getenv("ALPACA_API_KEY"),
    secret_key=os.getenv("ALPACA_SECRET_KEY"),
)

INVALID_RE = re.compile(r"invalid symbol: ([^\"}\s]+)")

frames = []
rejected = []
for i in range(0, len(symbols), CHUNK):
    batch = symbols[i:i + CHUNK]
    # One bad symbol rejects the whole request, so drop offenders and retry
    # until the batch is clean (or empty).
    while batch:
        try:
            resp = client.get_stock_bars(
                StockBarsRequest(
                    symbol_or_symbols=batch,
                    timeframe=TimeFrame.Day,
                    start=START,
                    end=END,
                    adjustment=Adjustment.ALL,
                )
            )
            df = resp.df
            if df is not None and not df.empty:
                frames.append(df.reset_index()[["symbol", "timestamp", "close"]])
            got = 0 if df is None or df.empty else df.index.get_level_values(0).nunique()
            print(f"  batch {i//CHUNK}: {len(batch)} req -> {got} returned", file=sys.stderr)
            break
        except Exception as e:
            m = INVALID_RE.search(str(e))
            if not m or m.group(1) not in batch:
                print(f"  batch {i//CHUNK} FAILED unrecoverably: {e}", file=sys.stderr)
                break
            bad = m.group(1)
            rejected.append(bad)
            batch = [s for s in batch if s != bad]
            print(f"  batch {i//CHUNK}: dropped invalid symbol {bad!r}, retrying", file=sys.stderr)

bars = pd.concat(frames, ignore_index=True)
bars["date"] = pd.to_datetime(bars["timestamp"], utc=True).dt.date
bars = bars[["symbol", "date", "close"]].drop_duplicates(["symbol", "date"])
bars.to_csv(OUT, index=False)

print(f"\nwrote {len(bars):,} rows, {bars.symbol.nunique()} symbols -> {OUT}", file=sys.stderr)
missing = sorted(set(symbols) - set(bars.symbol.unique()))
print(f"no data for {len(missing)} symbols: {missing[:25]}", file=sys.stderr)
