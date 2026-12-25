"""The insider study's declared rules and estimators, checked in isolation.

INSIDER_PREDECLARATION §2i / A1.6 (classification), §5 / A1.5 (Driscoll–Kraay
in the summed form), §6 (the power gate's arithmetic). None of these touch the
network or the archive.
"""

import math
from datetime import date

import pandas as pd
import pytest

from research.studies.insider_funnel import (
    N_REQUIRED, classify_owners, event_class,
)
from research.studies.insider_study import dk_se
from research.studies.m1_robustness import _bartlett_hac


def _rows(owner, dates):
    return pd.DataFrame({"owner_cik": [owner] * len(dates),
                         "trans_date": [date.fromisoformat(d) for d in dates]})


def test_routine_requires_same_month_in_each_of_three_prior_years():
    df = _rows("A", ["2013-03-05", "2014-03-09", "2015-03-02", "2016-03-11"])
    assert classify_owners(df).iloc[-1] == "routine"


def test_opportunistic_when_history_exists_but_months_differ():
    df = _rows("B", ["2013-03-05", "2014-07-09", "2015-03-02", "2016-11-11"])
    assert classify_owners(df).iloc[-1] == "opportunistic"


def test_unclassified_without_three_prior_years():
    df = _rows("C", ["2014-03-05", "2015-03-02", "2016-03-11"])   # only two prior years
    assert classify_owners(df).iloc[-1] == "unclassified"
    assert classify_owners(df).iloc[0] == "unclassified"


def test_event_class_rule_a1_6():
    assert event_class(["routine", "opportunistic"]) == "opportunistic"
    assert event_class(["routine", "routine"]) == "routine"
    assert event_class(["routine", "unclassified"]) == "unclassified"
    assert event_class(["unclassified"]) == "unclassified"


def test_dk_matches_m1_when_one_event_per_session_and_dense():
    # A dense series with one observation per session: the summed form must
    # agree with M1's `_bartlett_hac` at the same lag.
    vals = [((i * 7919) % 97) / 10.0 - 4.8 for i in range(400)]
    series = list(zip(range(400), vals))
    assert dk_se(range(400), vals, lag=21) == pytest.approx(_bartlett_hac(series, lag=21), rel=0.06)


def test_dk_lag_zero_is_the_iid_se():
    vals = [1.0, 2.0, 4.0, 8.0, 3.0, 5.0]
    n = len(vals); mu = sum(vals) / n
    iid = math.sqrt(sum((v - mu) ** 2 for v in vals)) / n
    assert dk_se(range(n), vals, lag=0) == pytest.approx(iid)


def test_dk_sums_same_session_events_instead_of_overwriting():
    # Two events on one session are SUMMED into that session's h_t (their
    # deviations partly cancel — that is the cross-sectional dependence DK
    # absorbs). Keying by session and overwriting, as M1's form does, would
    # keep only the last one.
    vals = [1.0, 3.0, 5.0, 2.0]                   # mean 2.75
    dev = [v - 2.75 for v in vals]                # -1.75, +0.25, +2.25, -0.75
    summed = (dev[0] + dev[1]) ** 2 + dev[2] ** 2 + dev[3] ** 2
    overwritten = dev[1] ** 2 + dev[2] ** 2 + dev[3] ** 2
    got = dk_se([0, 0, 1, 2], vals, lag=0)
    assert got == pytest.approx(math.sqrt(summed) / 4)
    assert got != pytest.approx(math.sqrt(overwritten) / 4)


def test_power_gate_constant_is_the_screens_number():
    assert N_REQUIRED == 6821


def test_all_trades_map_classifies_where_purchases_only_cannot():
    # PREDECLARATION_2 §1: sales count as activity. An owner who bought once in
    # 2016 but SOLD in 2013/2014/2015 is unclassified under study 1's rule and
    # opportunistic under study 2's.
    from research.studies.insider_funnel import activity_map
    buys = _rows("D", ["2016-05-03"])
    act = pd.DataFrame({"owner_cik": ["D"] * 3, "year": [2013, 2014, 2015],
                        "month": [1, 7, 11], "code": ["S", "S", "S"], "n": [1, 1, 1]})
    assert classify_owners(buys).iloc[0] == "unclassified"
    assert classify_owners(buys, activity_map(act=act)).iloc[0] == "opportunistic"
    act_same_month = act.assign(month=5)
    assert classify_owners(buys, activity_map(act=act_same_month)).iloc[0] == "routine"
