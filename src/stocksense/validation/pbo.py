import math
from itertools import combinations

import numpy as np
import pandas as pd

from stocksense.metrics.metrics import TRADING_DAYS, daily_returns


def _slice_sharpes(slice_sum: np.ndarray, slice_sum_sq: np.ndarray, slice_n: np.ndarray, idx: tuple[int, ...], scale: float) -> np.ndarray:
    n_obs = int(slice_n[list(idx)].sum())
    total = slice_sum[list(idx)].sum(axis=0)
    total_sq = slice_sum_sq[list(idx)].sum(axis=0)

    mean = total / n_obs
    var = (total_sq - n_obs * (mean**2)) / (n_obs - 1)
    std = np.sqrt(np.maximum(var, 0.0))

    sharpes = np.zeros_like(mean, dtype=float)
    pos_std = std > 0
    sharpes[pos_std] = (mean[pos_std] / std[pos_std]) * scale

    zero_std = ~pos_std
    sharpes[zero_std & (mean > 0)] = np.inf
    sharpes[zero_std & (mean < 0)] = -np.inf
    return sharpes


def probability_of_backtest_overfitting(
    returns: pd.DataFrame | np.ndarray,
    n_slices: int = 16,
    trading_days: int = TRADING_DAYS,
) -> dict:
    """Compute Probability of Backtest Overfitting (PBO) via CSCV.

    Implements Bailey, Borwein, Lopez de Prado & Zhu (2017). Partitions the
    (T x N) return matrix into `n_slices` equal blocks and evaluates all
    C(n_slices, n_slices / 2) in-sample / out-of-sample combinations.
    """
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

    # Trim the oldest remainder rows so every slice has identical length
    used = rows_per_slice * n_slices
    trimmed = matrix[-used:]
    slices = trimmed.reshape(n_slices, rows_per_slice, n_strategies)

    # Precompute sufficient statistics per slice so all C(S, S/2) splits run fast
    slice_sum = slices.sum(axis=1)
    slice_sum_sq = (slices**2).sum(axis=1)
    slice_n = np.full(n_slices, rows_per_slice, dtype=int)

    scale = math.sqrt(trading_days)
    all_slices = set(range(n_slices))
    half = n_slices // 2

    logits = []
    oos_ranks = []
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
        logit = math.log(omega / (1.0 - omega))

        logits.append(logit)
        oos_ranks.append(omega)
        is_winner_sharpes.append(float(sr_is[winner]))
        oos_winner_sharpes.append(float(winner_oos))

    logits_arr = np.array(logits, dtype=float)
    oos_ranks_arr = np.array(oos_ranks, dtype=float)
    is_arr = np.array(is_winner_sharpes, dtype=float)
    oos_arr = np.array(oos_winner_sharpes, dtype=float)

    return {
        "pbo": float(np.mean(logits_arr < 0.0)),
        "prob_oos_loss": float(np.mean(oos_arr < 0.0)),
        "mean_is_winner_sharpe": float(np.mean(is_arr)),
        "mean_oos_winner_sharpe": float(np.mean(oos_arr)),
        "median_logit": float(np.median(logits_arr)),
        "logits": logits_arr,
        "oos_ranks": oos_ranks_arr,
        "n_combinations": len(logits_arr),
        "n_slices": n_slices,
        "n_strategies": n_strategies,
    }


def pbo_from_totals(
    totals: dict[str, pd.Series],
    n_slices: int = 16,
    trading_days: int = TRADING_DAYS,
) -> dict:
    """Compute PBO from a mapping of `{strategy_name: equity_curve}`."""
    if len(totals) < 2:
        raise ValueError("Need at least 2 strategies to compute PBO")
    returns_df = pd.DataFrame({name: daily_returns(series) for name, series in totals.items()}).dropna()
    return probability_of_backtest_overfitting(
        returns_df, n_slices=n_slices, trading_days=trading_days
    )
