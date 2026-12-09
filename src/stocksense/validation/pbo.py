import math
from itertools import combinations

import numpy as np
import pandas as pd

from stocksense.metrics.metrics import TRADING_DAYS, daily_returns


def _slice_sharpes(slice_sum, slice_sum_sq, slice_n, idx, scale):
    n_obs = int(slice_n[list(idx)].sum())
    total = slice_sum[list(idx)].sum(axis=0)
    total_sq = slice_sum_sq[list(idx)].sum(axis=0)

    mean = total / n_obs
    var = (total_sq - n_obs * mean**2) / (n_obs - 1)
    std = np.sqrt(np.maximum(var, 0.0))

    sharpes = np.zeros_like(mean, dtype=float)
    has_spread = std > 0
    sharpes[has_spread] = mean[has_spread] / std[has_spread] * scale

    flat = ~has_spread
    sharpes[flat & (mean > 0)] = np.inf
    sharpes[flat & (mean < 0)] = -np.inf
    return sharpes


# Probability of Backtest Overfitting (Bailey, Borwein, Lopez de Prado, Zhu 2017).
# Cut the days into n_slices blocks, try every way of using half as in-sample and half as
# out-of-sample, and count how often the in-sample winner ends up below the median out of sample.
def probability_of_backtest_overfitting(returns, n_slices=16, trading_days=TRADING_DAYS):
    if n_slices < 4 or n_slices % 2 != 0:
        raise ValueError("n_slices must be an even integer >= 4")

    matrix = np.asarray(returns, dtype=float)
    if matrix.ndim != 2:
        raise ValueError("returns must be a 2D table of (days x strategies)")

    n_days, n_strategies = matrix.shape
    if n_strategies < 2:
        raise ValueError("Need at least 2 strategies to measure overfitting")
    if np.isnan(matrix).any():
        raise ValueError("returns matrix cannot contain NaN values")

    rows_per_slice = n_days // n_slices
    if rows_per_slice < 2:
        raise ValueError("Not enough days for the requested number of slices")

    used = rows_per_slice * n_slices
    slices = matrix[-used:].reshape(n_slices, rows_per_slice, n_strategies)

    slice_sum = slices.sum(axis=1)
    slice_sum_sq = (slices**2).sum(axis=1)
    slice_n = np.full(n_slices, rows_per_slice, dtype=int)

    scale = math.sqrt(trading_days)
    all_slices = set(range(n_slices))
    half = n_slices // 2

    logits = []
    is_winner_sharpes = []
    oos_winner_sharpes = []

    for is_idx in combinations(range(n_slices), half):
        oos_idx = tuple(sorted(all_slices - set(is_idx)))

        sr_is = _slice_sharpes(slice_sum, slice_sum_sq, slice_n, is_idx, scale)
        sr_oos = _slice_sharpes(slice_sum, slice_sum_sq, slice_n, oos_idx, scale)

        winner = int(np.argmax(sr_is))
        winner_oos = sr_oos[winner]

        less = float(np.sum(sr_oos < winner_oos))
        equal = float(np.sum(sr_oos == winner_oos))
        rank = less + (equal + 1.0) / 2.0
        omega = rank / (n_strategies + 1.0)

        logits.append(math.log(omega / (1.0 - omega)))
        is_winner_sharpes.append(float(sr_is[winner]))
        oos_winner_sharpes.append(float(winner_oos))

    logits = np.array(logits, dtype=float)
    is_winner_sharpes = np.array(is_winner_sharpes, dtype=float)
    oos_winner_sharpes = np.array(oos_winner_sharpes, dtype=float)

    return {
        "pbo": float(np.mean(logits <= 0.0)),
        "prob_oos_loss": float(np.mean(oos_winner_sharpes < 0.0)),
        "mean_is_winner_sharpe": float(np.mean(is_winner_sharpes)),
        "mean_oos_winner_sharpe": float(np.mean(oos_winner_sharpes)),
        "median_logit": float(np.median(logits)),
        "logits": logits,
        "oos_ranks": None,
        "n_combinations": len(logits),
        "n_slices": n_slices,
        "n_strategies": n_strategies,
    }


def pbo_from_totals(totals, n_slices=16, trading_days=TRADING_DAYS):
    if len(totals) < 2:
        raise ValueError("Need at least 2 strategies to compute PBO")
    returns = pd.DataFrame({name: daily_returns(series) for name, series in totals.items()}).dropna()
    return probability_of_backtest_overfitting(returns, n_slices=n_slices, trading_days=trading_days)