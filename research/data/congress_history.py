"""Full congressional disclosure history from Quiver's bulk endpoint (S13.1).

`data/congress.py` reads `/beta/live/congresstrading`, which returns the most
recent ~1,000 rows. That is why `captrader.db` holds only 14 months of
disclosures: the bot never asked for more. The CH-032 Architect's finding is
that the bot's ingestion window, not the data, is what limits every conditional
measurement to 13 non-overlapping clusters:

    "Run the conditional design over the full Quiver history, not the bot's
    14 months, with non-overlapping windows... That is the study that should
    have existed before Phase 1 ever ran."

`/beta/bulk/congresstrading` returns the whole archive. Read-only, cached, and
never written to `captrader.db` — the research harness imports the bot and is
never imported by it.

**Schema note.** The bulk endpoint's field names differ from live's, and the
difference is exactly the one CH-024 found the bot getting wrong:

    live                      bulk
    ReportDate  (disclosure)  Filed
    TransactionDate (traded)  Traded
    Representative            Name
    Range                     Trade_Size_USD

`Filed` is the only clock a trader could act on, and it is the one used here.

**Correction to the record.** CH-024 and CLAUDE.md state the two clocks are
"~122 days" apart at the median. Over the full archive — 58,494 purchases with
both dates — the median lag is **28 days** (mean 50, p10 10, p90 56; 1,442 rows
exceed a year and 25 are negative, both data errors). The 122-day figure is a
property of Alan Armstrong's July 2026 batch (n=320, median **116d**), which
was 33% of the sample the bot happened to be looking at. A one-batch artifact
was generalised into a binding document.
"""

import os
import re
import sys

import pandas as pd
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache")
BULK_URL = "https://api.quiverquant.com/beta/bulk/congresstrading"
_TIMEOUT = 180

# Explicitly non-equity instrument types. A DENY-list, not an allow-list:
# TickerType is missing on 60% of the archive and missing rows DOMINATE
# 2014-2018, so an allow-list would silently delete the early regimes that
# are the entire reason for running over the full history.
_NON_EQUITY = {
    "OP", "STOCK OPTION", "OTHER SECURITIES", "OT", "GS", "CS", "HN",
    "CORPORATE BOND", "CRYPTOCURRENCY", "AB", "CT", "ET", "OI", "OL",
    "PS", "RS", "SA",
}

# Plain US equity symbols. The missing-type rows carry junk that would
# otherwise reach Alpaca one rejected batch at a time: '2', '44', '4491235',
# 'AAM-PA' (a preferred), '1AMT.MI' (a Milan listing).
_SYMBOL_OK = re.compile(r"^[A-Z]{1,5}$")


def _normalise(df):
    """Coerce dtypes ONCE, on both the fetch and the cache path.

    A CSV round-trip turns None into NaN, so `astype(str)` yields "NONE" on a
    fresh fetch and "NAN" from cache. An earlier version of this module had
    "NAN" in an allow-list, which made the cached run admit 38,643 events
    where the fetching run admitted 17,185 — the study behaving differently
    on its second run than its first, which is the exact failure `bars.py`
    normalises dates to prevent.
    """
    out = df.copy()
    # Fail closed, not open. Without this the deny-list silently denies
    # nothing if Quiver renames or drops the column, and options and bonds
    # enter the equity panel with no warning.
    assert "TickerType" in out.columns, (
        "bulk response has no TickerType column — the non-equity deny-list "
        "would admit options, bonds and crypto silently")
    out["TickerType"] = out["TickerType"].fillna("").astype(str).str.strip().str.upper()
    for col in ("Ticker", "Name", "Transaction"):
        if col in out.columns:
            out[col] = out[col].fillna("").astype(str).str.strip()
    return out


def fetch_bulk(refresh=False):
    """The full disclosure archive as a DataFrame. Cached; read-only."""
    cache_file = os.path.join(CACHE, "congress_bulk.csv.gz")
    if os.path.exists(cache_file) and not refresh:
        print(f"  [cache] {cache_file}", file=sys.stderr)
        return _normalise(pd.read_csv(cache_file, low_memory=False))

    key = os.environ.get("QUIVER_API_KEY")
    if not key:
        raise RuntimeError("QUIVER_API_KEY not set")

    print(f"  fetching {BULK_URL} ...", file=sys.stderr)
    r = requests.get(BULK_URL, timeout=_TIMEOUT,
                     headers={"Authorization": f"Token {key}",
                              "Accept": "application/json"})
    r.raise_for_status()
    df = pd.DataFrame(r.json())
    os.makedirs(CACHE, exist_ok=True)
    df.to_csv(cache_file, index=False, compression="gzip")
    print(f"  wrote {len(df):,} rows -> {cache_file}", file=sys.stderr)
    return _normalise(df)


def purchase_events(refresh=False, min_year=None):
    """Distinct (ticker, filed_date, filer) purchases, normalised.

    Filters mirror the shipped screener's *transaction-type* rule only
    (`congress.transaction_types: ["Purchase"]`). The amount floor and the
    staleness window are deliberately NOT applied: this study measures the
    selector, and pre-filtering the population with dials that CH-006/CH-011
    moved would confound the measurement with the dial history.
    """
    df = fetch_bulk(refresh=refresh)
    n0 = len(df)

    df = df[df["Transaction"].str.lower().str.startswith("purchase")].copy()
    n1 = len(df)

    df["filed"] = pd.to_datetime(df["Filed"], errors="coerce").dt.date
    df["traded"] = pd.to_datetime(df["Traded"], errors="coerce").dt.date
    df["ticker"] = df["Ticker"].str.upper()
    df["filer"] = df["Name"]

    df = df[df["filed"].notna()]
    # Deny-list, not allow-list — see _NON_EQUITY.
    df = df[~df["TickerType"].isin(_NON_EQUITY)]
    n2 = len(df)
    df = df[df["ticker"].map(lambda t: bool(_SYMBOL_OK.match(t)))]
    n3 = len(df)
    if min_year:
        df = df[[d.year >= min_year for d in df["filed"]]]

    # Attrition printed, never silent. A quietly halved sample is
    # indistinguishable from a legitimately small one.
    print(f"  {n0:,} rows -> {n1:,} purchases -> {n2:,} non-option "
          f"-> {n3:,} plain equity symbols -> {len(df):,} in window",
          file=sys.stderr)

    out = (df[["ticker", "filed", "traded", "filer"]]
           .drop_duplicates(["ticker", "filed", "filer"])
           .sort_values(["filed", "ticker"])
           .reset_index(drop=True))
    return out
