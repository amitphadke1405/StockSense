import math

import numpy as np
import pandas as pd
import pytest

from stocksense.validation.pbo import pbo_from_totals, probability_of_backtest_overfitting


def test_pbo_zero_for_consistently_superior_strategy():
    # 40 days, 4 slices of 10 days -> C(4, 2) = 6 combinations
    # Strategy A has positive mean in every slice, Strategy B has negative mean
    rng = np.random.default_rng(1)
    good = rng.normal(0.01, 0.002, size=40)
    bad = rng.normal(-0.01, 0.002, size=40)
    returns = pd.DataFrame({"good": good, "bad": bad})

    result = probability_of_backtest_overfitting(returns, n_slices=4)
    assert result["n_combinations"] == 6
    assert result["pbo"] == 0.0
    assert result["prob_oos_loss"] == 0.0
    assert result["median_logit"] == pytest.approx(math.log(2.0))


def test_pbo_flags_pure_noise_strategies():
    # 1600 days x 50 pure random zero-mean strategies
    rng = np.random.default_rng(123)
    noise = rng.normal(0.0, 0.01, size=(1600, 50))
    result = probability_of_backtest_overfitting(noise, n_slices=8)

    assert result["n_combinations"] == 70
    assert result["mean_is_winner_sharpe"] > 0.5
    assert result["mean_oos_winner_sharpe"] < result["mean_is_winner_sharpe"] * 0.5
    assert result["pbo"] >= 0.30


def test_pbo_one_for_regime_overfit_pair():
    # 6 slices: Strategy A wins in slices 0..2 and loses in slices 3..5; B is -A.
    # Because each split picks 3 slices (odd), every IS/OOS pair has opposite regimes -> PBO = 1.0.
    pos = np.tile([0.02, -0.005], 15)
    neg = np.tile([-0.02, 0.005], 15)
    a = np.concatenate([pos, pos, pos, neg, neg, neg])
    b = -a
    returns = pd.DataFrame({"A": a, "B": b})

    result = probability_of_backtest_overfitting(returns, n_slices=6)
    assert result["n_combinations"] == 20
    assert result["pbo"] == 1.0


def test_pbo_from_totals():
    days = pd.bdate_range("2022-01-01", periods=101)
    rng = np.random.default_rng(7)
    r_good = rng.normal(0.01, 0.002, size=100)
    r_bad = rng.normal(-0.01, 0.002, size=100)

    def to_total(rets):
        vals = np.concatenate([[100000.0], 100000.0 * np.cumprod(1.0 + rets)])
        return pd.Series(vals, index=days)

    result = pbo_from_totals({"good": to_total(r_good), "bad": to_total(r_bad)}, n_slices=4)
    assert result["pbo"] == 0.0


def test_pbo_input_validation():
    df = pd.DataFrame({"a": [0.01] * 20, "b": [-0.01] * 20})
    with pytest.raises(ValueError):
        probability_of_backtest_overfitting(df, n_slices=5)
    with pytest.raises(ValueError):
        probability_of_backtest_overfitting(df, n_slices=2)
    with pytest.raises(ValueError):
        probability_of_backtest_overfitting(df[["a"]], n_slices=4)
    with pytest.raises(ValueError):
        probability_of_backtest_overfitting(df.iloc[:6], n_slices=4)
