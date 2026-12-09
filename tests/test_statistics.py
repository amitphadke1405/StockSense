import math
from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest

from stocksense.data.data_handler import DataHandler
from stocksense.engine.costs import Costs
from stocksense.engine.engine import Engine
from stocksense.metrics.metrics import cagr, max_drawdown, sharpe
from stocksense.strategies.buy_and_hold import BuyAndHold
from stocksense.validation.registry import TrialRegistry
from stocksense.validation.statistics import (
    block_bootstrap_ci,
    deflated_sharpe,
    evaluate_from_registry,
    expected_max_sharpe,
    probabilistic_sharpe,
    psr_from_total,
)


def make_equity_series(returns):
    values = [100000.0]
    for r in returns:
        values.append(values[-1] * (1.0 + r))
    days = pd.bdate_range("2020-01-01", periods=len(values))
    return pd.Series(values, index=days)


def test_psr_hand_verified_normal():
    # Annual SR = 1.0 -> daily SR = 1 / sqrt(252)
    # Normal returns (skew=0, excess_kurtosis=0 -> raw kurtosis=3)
    # var_sr = (1 + 0.5 * (1/252)) / (252 - 1)
    sr_daily = 1.0 / math.sqrt(252)
    sr_std = math.sqrt((1.0 + 0.5 * sr_daily**2) / 251)
    expected = NormalDist().cdf(sr_daily / sr_std)
    actual = probabilistic_sharpe(1.0, n_returns=252, skew=0.0, excess_kurtosis=0.0)
    assert actual == pytest.approx(expected)
    assert 0.83 < actual < 0.85


def test_psr_zero_sharpe_is_half():
    assert probabilistic_sharpe(0.0, n_returns=500) == pytest.approx(0.5)


def test_psr_penalizes_negative_skew_and_fat_tails():
    normal = probabilistic_sharpe(1.2, n_returns=252, skew=0.0, excess_kurtosis=0.0)
    skewed = probabilistic_sharpe(1.2, n_returns=252, skew=-1.5, excess_kurtosis=0.0)
    fat_tailed = probabilistic_sharpe(1.2, n_returns=252, skew=0.0, excess_kurtosis=10.0)
    assert skewed < normal
    assert fat_tailed < normal


def test_psr_increases_with_sample_size():
    short = probabilistic_sharpe(1.0, n_returns=252)
    long = probabilistic_sharpe(1.0, n_returns=2520)
    assert long > short > 0.8


def test_psr_from_total():
    rng = np.random.default_rng(7)
    returns = rng.normal(0.0005, 0.01, size=500)
    total = make_equity_series(returns)
    psr = psr_from_total(total)
    expected = probabilistic_sharpe(
        sharpe(total),
        n_returns=len(returns),
        skew=pd.Series(returns).skew(),
        excess_kurtosis=pd.Series(returns).kurt(),
    )
    assert psr == pytest.approx(expected)


def test_expected_max_sharpe_hand_verified():
    assert expected_max_sharpe(1, 0.25) == 0.0
    assert expected_max_sharpe(100, 0.0) == 0.0

    # Hand-checked for N=100, variance=0.25 (std=0.5)
    z = NormalDist()
    gamma = 0.5772156649015329
    expected = 0.5 * ((1 - gamma) * z.inv_cdf(0.99) + gamma * z.inv_cdf(1 - 1 / (100 * math.e)))
    assert expected_max_sharpe(100, 0.25) == pytest.approx(expected)
    assert expected_max_sharpe(500, 0.25) > expected_max_sharpe(100, 0.25)


def test_deflated_sharpe_flags_multiple_testing():
    # Winner has Sharpe 1.2 over 2 years, but 200 trials were run with std=0.5
    rng = np.random.default_rng(11)
    trial_sharpes = rng.normal(0.0, 0.5, size=200)
    psr = probabilistic_sharpe(1.2, n_returns=504)
    dsr = deflated_sharpe(1.2, n_returns=504, trial_sharpes=trial_sharpes)
    assert psr > 0.95
    assert dsr < 0.50


def test_evaluate_from_registry(tmp_path):
    days = pd.bdate_range("2022-01-01", periods=300)
    closes = [100 * (1.0005 + 0.01 * ((-1) ** i)) for i in range(300)]
    prices = pd.DataFrame(
        {
            "open_price": closes,
            "high_price": closes,
            "low_price": closes,
            "close_price": closes,
            "adjusted_close_price": closes,
            "volume": 1000,
        },
        index=days,
    )
    registry = TrialRegistry(tmp_path / "trials.csv")
    engine = Engine(BuyAndHold("AAA.NS"), {"AAA.NS": DataHandler(prices)}, 100000, costs=Costs.none())
    table = engine.run()
    registry.record("test", "AAA.NS", "Buy and hold", engine, table)

    result = evaluate_from_registry(table["total"], registry, symbol="AAA.NS")
    assert result["n_trials"] == 1
    assert result["expected_max_sharpe"] == 0.0
    assert result["dsr"] == pytest.approx(result["psr"])


def test_block_bootstrap_constant_growth():
    total = make_equity_series([0.001] * 100)
    ci = block_bootstrap_ci(total, metric_fn=cagr, block_size=10, n_boot=200, seed=1)
    assert ci["low"] == pytest.approx(ci["observed"])
    assert ci["high"] == pytest.approx(ci["observed"])


def test_block_bootstrap_brackets_and_confidence_width():
    rng = np.random.default_rng(99)
    total = make_equity_series(rng.normal(0.0004, 0.012, size=400))

    ci_80 = block_bootstrap_ci(total, metric_fn=sharpe, block_size=20, n_boot=500, confidence=0.80, seed=5)
    ci_95 = block_bootstrap_ci(total, metric_fn=sharpe, block_size=20, n_boot=500, confidence=0.95, seed=5)

    assert ci_95["low"] < ci_95["observed"] < ci_95["high"]
    assert (ci_95["high"] - ci_95["low"]) > (ci_80["high"] - ci_80["low"])

    dd_ci = block_bootstrap_ci(total, metric_fn=max_drawdown, block_size=20, n_boot=300, seed=5)
    assert dd_ci["low"] <= dd_ci["high"] <= 0.0
