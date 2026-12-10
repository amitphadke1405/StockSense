import pandas as pd
import pytest

from stocksense.engine.costs import Costs
from stocksense.product import longterm


def series(values, days):
    return pd.Series(values, index=pd.to_datetime(days), dtype=float)


def test_sip():
    close = series([100, 50], ["2020-01-01", "2020-02-03"])
    value, paid = longterm.sip(close, 1000, Costs.none())
    assert paid.iloc[-1] == 2000
    assert value.iloc[-1] == pytest.approx(1500)


def test_xirr():
    start, end = pd.Timestamp("2020-01-01"), pd.Timestamp("2021-01-01")
    assert longterm.xirr([(start, 100)], end, 110) == pytest.approx(0.10, abs=0.001)


def test_rolling():
    close = series([100, 110, 121], ["2020-01-01", "2021-01-01", "2022-01-01"])
    assert list(longterm.rolling(close, 1)) == pytest.approx([0.10, 0.10])


def test_worst_fall():
    close = series([100, 120, 60, 90, 130], pd.date_range("2020-01-01", periods=5))
    fall = longterm.worst_fall(close)
    assert fall["fall"] == pytest.approx(-0.5)
    assert fall["back"] == close.index[4]

def test_whole_shares():
    close = series([300, 400], ["2020-01-01", "2020-01-02"])
    assert list(longterm.lump_sum(close, 1000, Costs.none())) == [1000, 1300]


def test_sip_saves_up():
    close = series([1500, 1500], ["2020-01-01", "2020-02-03"])
    value, _ = longterm.sip(close, 1000, Costs.none())
    assert list(value) == [1000, 2000]