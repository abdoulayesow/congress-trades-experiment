"""`research/data/bars.py` must key its cache on the whole request.

The CH-032 addendum recorded this as the harness's "third occurrence" defect:
`bars.fetch` keyed its cache on `label` alone, so a study could reuse a
previous run's symbols after its universe changed. INSIDER_PREDECLARATION §9
item 2 makes a correct key a precondition for reading any insider result.
"""

from datetime import date

from alpaca.data.enums import Adjustment, DataFeed

from research.data.bars import cache_path

BASE = dict(symbols=["AAPL", "SPY"], start=date(2013, 1, 1), end=date(2014, 1, 1),
            adjustment=Adjustment.ALL, feed=DataFeed.SIP, label="x")


def _path(**over):
    return cache_path(**{**BASE, **over})


def test_same_request_same_path():
    assert _path() == _path()


def test_symbol_order_and_duplicates_do_not_matter():
    assert _path(symbols=["SPY", "AAPL", "AAPL"]) == _path()


def test_every_request_dimension_changes_the_path():
    assert _path(symbols=["AAPL", "SPY", "MSFT"]) != _path()
    assert _path(start=date(2012, 12, 31)) != _path()
    assert _path(end=date(2014, 1, 2)) != _path()
    assert _path(adjustment=Adjustment.SPLIT) != _path()
    assert _path(feed=DataFeed.IEX) != _path()


def test_label_is_cosmetic_and_cannot_collide():
    # Two different requests with the same label must never share a file.
    assert _path(label="same") != _path(label="same", symbols=["AAPL"])
    # And the label appears in the name for humans.
    assert "/bars_same_" in _path(label="same")
