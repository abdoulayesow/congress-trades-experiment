"""SEC Form 4 open-market insider purchases, 2006q1 -> latest, from the SEC's
own bulk data sets. The reproducibility artifact for INSIDER_PREDECLARATION.

Source: SEC *Insider Transactions Data Sets* — quarterly ZIPs of TSV tables
built from every Form 3/4/5 filed. Free, no key, no rate-limited per-filing
scraping. Every ZIP's SHA-256 is recorded in `insiders_manifest.json` beside
the parsed output, so a future reader can re-download and verify that the
archive this study ran on is the archive the SEC published.

What is kept: only rows with `TRANS_CODE = P` and `TRANS_ACQUIRED_DISP_CD = A`
(open-market purchase, acquired), joined to the submission and reporting-owner
tables. Nothing else from the predeclaration's §2 funnel is applied here —
that happens in `research/studies/insider_funnel.py`, in the declared order,
with the count printed at each step. Keeping the parse and the filters apart
is what lets the funnel's first row be checked against the raw file.

Read-only. Never touches `captrader.db`. The ZIPs land in the gitignored
`cache/insiders/`; the small parsed frame and the manifest go in `archive/`.

Run:  SEC_USER_AGENT="name email" venv/bin/python -m research.data.insider_history
"""

import hashlib
import io
import json
import os
import sys
import zipfile
from datetime import date

import pandas as pd
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache", "insiders")
ARCHIVE = os.path.join(HERE, "archive")
MANIFEST = os.path.join(ARCHIVE, "insiders_manifest.json")
EVENTS = os.path.join(ARCHIVE, "insider_purchases.csv.gz")
ACTIVITY = os.path.join(ARCHIVE, "insider_activity.csv.gz")

URL = ("https://www.sec.gov/files/structureddata/data/"
       "insider-transactions-data-sets/{y}q{q}_form345.zip")
FIRST_QUARTER = (2006, 1)

# The SEC requires a User-Agent that identifies the requester. It is read from
# the environment so no contact detail is committed to the repository.
_UA = os.environ.get("SEC_USER_AGENT", "CapTrader-research/1.0 (research harness)")

_SUB_COLS = ["ACCESSION_NUMBER", "FILING_DATE", "DOCUMENT_TYPE", "ISSUERCIK",
             "ISSUERNAME", "ISSUERTRADINGSYMBOL"]
_TRANS_COLS = ["ACCESSION_NUMBER", "SECURITY_TITLE", "TRANS_DATE", "TRANS_CODE",
               "TRANS_SHARES", "TRANS_PRICEPERSHARE", "TRANS_ACQUIRED_DISP_CD",
               "DIRECT_INDIRECT_OWNERSHIP"]
_OWNER_COLS = ["ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNERNAME",
               "RPTOWNER_RELATIONSHIP", "RPTOWNER_TITLE"]
_SEC_DATE = "%d-%b-%Y"   # e.g. 31-OCT-2025


def quarters(last=None):
    """(year, quarter) from 2006q1 through the last COMPLETE quarter."""
    today = last or date.today()
    # The data set for a quarter is posted after the quarter ends.
    last_q = (today.year, (today.month - 1) // 3)   # 0 => previous year's q4
    if last_q[1] == 0:
        last_q = (today.year - 1, 4)
    out = []
    y, q = FIRST_QUARTER
    while (y, q) <= last_q:
        out.append((y, q))
        y, q = (y, q + 1) if q < 4 else (y + 1, 1)
    return out


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _load_manifest():
    if os.path.exists(MANIFEST):
        with open(MANIFEST) as f:
            return json.load(f)
    return {}


def _save_manifest(m):
    os.makedirs(ARCHIVE, exist_ok=True)
    with open(MANIFEST, "w") as f:
        json.dump(m, f, indent=1, sort_keys=True)


def download(y, q, manifest):
    """Fetch one quarter's ZIP unless a verified copy already exists."""
    key = f"{y}q{q}"
    path = os.path.join(CACHE, f"{key}_form345.zip")
    if os.path.exists(path) and manifest.get(key, {}).get("sha256") == _sha256(path):
        return path
    os.makedirs(CACHE, exist_ok=True)
    r = requests.get(URL.format(y=y, q=q), headers={"User-Agent": _UA}, timeout=120)
    if r.status_code == 404:
        # The SEC posts a quarter's file some weeks after the quarter ends;
        # the newest quarter may not exist yet. Recorded, not fatal.
        print(f"  {key}: not yet published (404)", file=sys.stderr)
        return None
    r.raise_for_status()
    with open(path, "wb") as f:
        f.write(r.content)
    manifest[key] = {"sha256": _sha256(path), "bytes": len(r.content),
                     "url": URL.format(y=y, q=q)}
    print(f"  {key}: {len(r.content):,} bytes", file=sys.stderr)
    return path


def _read(zf, name, cols):
    with zf.open(name) as f:
        raw = f.read().decode("utf-8", errors="replace")
    df = pd.read_csv(io.StringIO(raw), sep="\t", dtype=str,
                     usecols=lambda c: c in cols, on_bad_lines="skip",
                     quoting=3)  # QUOTE_NONE: SEC TSVs are not quoted
    for c in cols:
        if c not in df.columns:
            df[c] = pd.NA
    return df[cols]


def parse(path):
    """One frame of code-P acquisitions for one quarter, one row per
    (transaction row x reporting owner). Also returns the submission count so
    the funnel's top line can be checked against the raw file."""
    with zipfile.ZipFile(path) as zf:
        sub = _read(zf, "SUBMISSION.tsv", _SUB_COLS)
        tr = _read(zf, "NONDERIV_TRANS.tsv", _TRANS_COLS)
        ro = _read(zf, "REPORTINGOWNER.tsv", _OWNER_COLS)
    tr = tr[(tr.TRANS_CODE == "P") & (tr.TRANS_ACQUIRED_DISP_CD == "A")]
    df = tr.merge(sub, on="ACCESSION_NUMBER", how="inner")
    df = df.merge(ro, on="ACCESSION_NUMBER", how="left")
    return df, len(sub)


def _normalise(df):
    """Identical types whether the frame was just parsed or read back from
    the archive — the invariant a study needs so its second run cannot differ
    from its first."""
    out = pd.DataFrame({
        "accession": df["ACCESSION_NUMBER"].astype(str),
        "filing_date": pd.to_datetime(df["FILING_DATE"], format=_SEC_DATE, errors="coerce").dt.date,
        "doc_type": df["DOCUMENT_TYPE"].astype(str),
        "issuer_cik": df["ISSUERCIK"].astype(str),
        "issuer_name": df["ISSUERNAME"].astype(str),
        "symbol": df["ISSUERTRADINGSYMBOL"].astype("string").str.strip().str.upper(),
        "security_title": df["SECURITY_TITLE"].astype("string"),
        "trans_date": pd.to_datetime(df["TRANS_DATE"], format=_SEC_DATE, errors="coerce").dt.date,
        "shares": pd.to_numeric(df["TRANS_SHARES"], errors="coerce"),
        "price": pd.to_numeric(df["TRANS_PRICEPERSHARE"], errors="coerce"),
        "ownership": df["DIRECT_INDIRECT_OWNERSHIP"].astype("string"),
        "owner_cik": df["RPTOWNERCIK"].astype("string"),
        "owner_name": df["RPTOWNERNAME"].astype("string"),
        "relationship": df["RPTOWNER_RELATIONSHIP"].astype("string"),
        "owner_title": df["RPTOWNER_TITLE"].astype("string"),
        "quarter": df["quarter"].astype(str),
    })
    out["value"] = out["shares"] * out["price"]
    return out.reset_index(drop=True)


def _read_archive():
    df = pd.read_csv(EVENTS, dtype=str)
    # Re-run through the same normaliser: dates come back as ISO strings.
    df = df.rename(columns=str.upper)
    df = df.rename(columns={
        "ACCESSION": "ACCESSION_NUMBER", "DOC_TYPE": "DOCUMENT_TYPE",
        "ISSUER_CIK": "ISSUERCIK", "ISSUER_NAME": "ISSUERNAME",
        "SYMBOL": "ISSUERTRADINGSYMBOL", "OWNERSHIP": "DIRECT_INDIRECT_OWNERSHIP",
        "OWNER_CIK": "RPTOWNERCIK", "OWNER_NAME": "RPTOWNERNAME",
        "RELATIONSHIP": "RPTOWNER_RELATIONSHIP", "OWNER_TITLE": "RPTOWNER_TITLE",
        "SHARES": "TRANS_SHARES", "PRICE": "TRANS_PRICEPERSHARE",
        "QUARTER": "quarter",
    })
    for c in ("FILING_DATE", "TRANS_DATE"):
        df[c] = pd.to_datetime(df[c], errors="coerce").dt.strftime(_SEC_DATE).str.upper()
    return _normalise(df)


def purchases(refresh=False):
    """Every code-P acquisition row, all quarters. Cached in the archive."""
    if os.path.exists(EVENTS) and not refresh:
        print(f"  [archive] {EVENTS}", file=sys.stderr)
        return _read_archive()

    manifest = _load_manifest()
    frames = []
    for y, q in quarters():
        path = download(y, q, manifest)
        if path is None:
            continue
        df, n_sub = parse(path)
        df["quarter"] = f"{y}q{q}"
        manifest[f"{y}q{q}"]["submissions"] = n_sub
        manifest[f"{y}q{q}"]["code_p_rows"] = int(len(df))
        frames.append(df)
        _save_manifest(manifest)
    out = _normalise(pd.concat(frames, ignore_index=True))
    os.makedirs(ARCHIVE, exist_ok=True)
    out.to_csv(EVENTS, index=False, compression="gzip")
    print(f"  wrote {len(out):,} rows -> {EVENTS}", file=sys.stderr)
    return out


def _parse_activity(path):
    """Owner x year x month x code counts of open-market trades (P and S),
    every Form 3/4/5 document including amendments — INSIDER_PREDECLARATION_2 §1."""
    with zipfile.ZipFile(path) as zf:
        tr = _read(zf, "NONDERIV_TRANS.tsv", ["ACCESSION_NUMBER", "TRANS_DATE", "TRANS_CODE"])
        ro = _read(zf, "REPORTINGOWNER.tsv", ["ACCESSION_NUMBER", "RPTOWNERCIK"])
    tr = tr[tr.TRANS_CODE.isin(["P", "S"])].merge(ro, on="ACCESSION_NUMBER", how="inner")
    d = pd.to_datetime(tr.TRANS_DATE, format=_SEC_DATE, errors="coerce")
    tr = tr.assign(year=d.dt.year, month=d.dt.month).dropna(subset=["year", "RPTOWNERCIK"])
    return (tr.groupby(["RPTOWNERCIK", "year", "month", "TRANS_CODE"]).size()
              .rename("n").reset_index()
              .rename(columns={"RPTOWNERCIK": "owner_cik", "TRANS_CODE": "code"}))


def activity(refresh=False):
    """All-trades activity for the paper-faithful classification. Cached."""
    if os.path.exists(ACTIVITY) and not refresh:
        print(f"  [archive] {ACTIVITY}", file=sys.stderr)
        return pd.read_csv(ACTIVITY, dtype={"owner_cik": str, "code": str})
    manifest = _load_manifest()
    frames = []
    for y, q in quarters():
        path = download(y, q, manifest)
        if path is None:
            continue
        frames.append(_parse_activity(path))
    out = (pd.concat(frames, ignore_index=True)
             .groupby(["owner_cik", "year", "month", "code"])["n"].sum().reset_index())
    out["year"] = out.year.astype(int); out["month"] = out.month.astype(int)
    out.to_csv(ACTIVITY, index=False, compression="gzip")
    print(f"  wrote {len(out):,} owner-month rows -> {ACTIVITY}", file=sys.stderr)
    return out


def main():
    if "--activity" in sys.argv:
        a = activity(refresh="--refresh" in sys.argv)
        print(f"activity rows: {len(a):,}   owners: {a.owner_cik.nunique():,}   "
              f"years {a.year.min()}-{a.year.max()}   by code: {a.groupby('code').n.sum().to_dict()}")
        return
    df = purchases(refresh="--refresh" in sys.argv)
    m = _load_manifest()
    print(f"quarters: {len(m)}   submissions: {sum(v.get('submissions', 0) for v in m.values()):,}")
    print(f"code-P acquisition rows: {len(df):,}   "
          f"filing dates {df.filing_date.min()} -> {df.filing_date.max()}")
    print(f"distinct issuers: {df.issuer_cik.nunique():,}   distinct owners: {df.owner_cik.nunique():,}")
    by_year = df.groupby(pd.to_datetime(df.filing_date).dt.year).size()
    print("rows by filing year:")
    print(by_year.to_string())


if __name__ == "__main__":
    main()
