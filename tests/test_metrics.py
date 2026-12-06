import pandas as pd
import pytest

from stocksense.metrics.metrics import cagr, drawdown, max_drawdown, sharpe, turnover, volatility


# a value series with one number per day, like the Engine's "total" column
def series(values):
    days = pd.date_range("2024-01-01", periods=len(values), freq="B")
    return pd.Series(values, index=days)


# two values exactly 4 years apart (1461 days)
def four_years(start_value, end_value):
    days = pd.to_datetime(["2020-01-01", "2024-01-01"])
    return pd.Series([start_value, end_value], index=days)


def test_cagr():
    # 100 to 146.41 in 4 years is 1.1 to the power 4, so 10 percent a year
    assert cagr(four_years(100, 146.41)) == pytest.approx(0.10)


def test_volatility():
    # daily returns are +10%, -10%, +10%, and their spread is 0.11547
    assert volatility(series([100, 110, 99, 108.9])) == pytest.approx(0.11547 * 252 ** 0.5, rel=1e-4)


def test_steady_growth_volatility():
    # growing exactly 1 percent every day means no bumpiness at all
    values = [100 * 1.01 ** n for n in range(30)]
    assert volatility(series(values)) == pytest.approx(0, abs=1e-9)


def test_max_drawdown():
    # peak 150, then down to 90
    assert max_drawdown(series([100, 150, 90, 120])) == pytest.approx(-0.40)


def test_no_drawdown():
    assert max_drawdown(series([100, 110, 120])) == 0


def test_drawdown_today():
    # on the last day we are at 120 while the peak was 150
    assert drawdown(series([100, 150, 90, 120])).iloc[-1] == pytest.approx(-0.20)


def test_sharpe():
    # mean 0.0333 divided by spread 0.11547, scaled to a year
    assert sharpe(series([100, 110, 99, 108.9])) == pytest.approx(0.288675 * 252 ** 0.5, rel=1e-4)


def test_sharpe_risk_free():
    # a higher risk-free rate means less reward for the risk
    values = series([100, 110, 99, 108.9])
    assert sharpe(values, 0.07) < sharpe(values, 0.0)


def test_sharpe_flat():
    # no bumpiness means Sharpe cannot be calculated
    assert pd.isna(sharpe(series([100, 100, 100, 100])))


def test_turnover():
    # 400 traded on an account worth 100 for 4 years is 1 time a year
    assert turnover(400, four_years(100, 100)) == pytest.approx(1.0)