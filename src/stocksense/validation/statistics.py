import math
from statistics import NormalDist

import numpy as np
import pandas as pd

from stocksense.metrics.metrics import TRADING_DAYS, daily_returns, sharpe

EULER_GAMMA = 0.5772156649015329
_NORMAL = NormalDist()


def _clean_moment(value: float) -> float:
    return 0.0 if pd.isna(value) else float(value)


def probabilistic_sharpe(
    sharpe_ratio: float,
    n_returns: int,
    skew: float = 0.0,
    excess_kurtosis: float = 0.0,
    benchmark_sharpe: float = 0.0,
    trading_days: int = TRADING_DAYS,
) -> float:
    """Probability that the true Sharpe ratio exceeds `benchmark_sharpe`.

    Implements Bailey & Lopez de Prado (2012). Inputs `sharpe_ratio` and
    `benchmark_sharpe` are annualized (matching `metrics.sharpe`), and
    `excess_kurtosis` is Fisher's excess kurtosis (0 for a normal distribution).
    """
    if n_returns < 2:
        raise ValueError("Need at least 2 return observations for PSR")
    if trading_days <= 0:
        raise ValueError("trading_days must be positive")
    if pd.isna(sharpe_ratio) or pd.isna(benchmark_sharpe):
        return float("nan")

    # PSR uses per-bar (daily) Sharpe because skewness, kurtosis, and T are per-bar
    scale = math.sqrt(trading_days)
    sr = float(sharpe_ratio) / scale
    sr0 = float(benchmark_sharpe) / scale

    skew = _clean_moment(skew)
    raw_kurtosis = _clean_moment(excess_kurtosis) + 3.0

    # Small samples with unbiased moments can rarely dip below 0; clamp safely
    sr_var = (1.0 - skew * sr + ((raw_kurtosis - 1.0) / 4.0) * (sr**2)) / (n_returns - 1)
    sr_std = math.sqrt(max(sr_var, 1e-12))

    z_score = (sr - sr0) / sr_std
    return _NORMAL.cdf(z_score)


def psr_from_total(
    total: pd.Series,
    benchmark_sharpe: float = 0.0,
    risk_free: float = 0.0,
    trading_days: int = TRADING_DAYS,
) -> float:
    """Compute Probabilistic Sharpe Ratio directly from a daily equity curve."""
    returns = daily_returns(total)
    sr = sharpe(total, risk_free=risk_free)
    return probabilistic_sharpe(
        sharpe_ratio=sr,
        n_returns=len(returns),
        skew=returns.skew(),
        excess_kurtosis=returns.kurt(),
        benchmark_sharpe=benchmark_sharpe,
        trading_days=trading_days,
    )


def expected_max_sharpe(n_trials: int, sharpe_variance: float) -> float:
    """Expected maximum Sharpe ratio across `n_trials` under the null (SR = 0).

    Implements Bailey & Lopez de Prado (2014), Eq. 8. Because the scaling
    between daily and annualized Sharpe is linear, `sharpe_variance` and the
    returned benchmark share the same frequency (annualized when using
    `metrics.sharpe`).
    """
    if n_trials < 1:
        raise ValueError("n_trials must be at least 1")
    if sharpe_variance < 0:
        raise ValueError("sharpe_variance cannot be negative")
    if n_trials == 1 or sharpe_variance == 0:
        return 0.0

    z_max = (1.0 - EULER_GAMMA) * _NORMAL.inv_cdf(1.0 - 1.0 / n_trials) + EULER_GAMMA * (
        _NORMAL.inv_cdf(1.0 - 1.0 / (n_trials * math.e))
    )
    return math.sqrt(sharpe_variance) * z_max


def deflated_sharpe(
    sharpe_ratio: float,
    n_returns: int,
    trial_sharpes,
    skew: float = 0.0,
    excess_kurtosis: float = 0.0,
    n_trials: int | None = None,
    trading_days: int = TRADING_DAYS,
) -> float:
    """Deflated Sharpe Ratio adjusting PSR for multiple-testing selection bias."""
    valid_sharpes = [float(x) for x in trial_sharpes if not pd.isna(x)]
    count = len(valid_sharpes) if n_trials is None else int(n_trials)
    if count < 1:
        raise ValueError("Need at least 1 trial for DSR")

    sr_var = float(np.var(valid_sharpes, ddof=1)) if len(valid_sharpes) >= 2 else 0.0
    sr_star = expected_max_sharpe(count, sr_var)
    return probabilistic_sharpe(
        sharpe_ratio=sharpe_ratio,
        n_returns=n_returns,
        skew=skew,
        excess_kurtosis=excess_kurtosis,
        benchmark_sharpe=sr_star,
        trading_days=trading_days,
    )


def evaluate_from_registry(
    total: pd.Series,
    registry,
    symbol: str | None = None,
    risk_free: float = 0.0,
    trading_days: int = TRADING_DAYS,
) -> dict:
    """Evaluate an equity curve's PSR and DSR against logged trials in `registry`."""
    trials = registry.read()
    if symbol is not None:
        trials = trials[trials["symbol"] == symbol]
    if not trials.empty:
        trials = trials.drop_duplicates(subset=["symbol", "strategy", "params"], keep="last")

    returns = daily_returns(total)
    sr = sharpe(total, risk_free=risk_free)
    skew = _clean_moment(returns.skew())
    kurt = _clean_moment(returns.kurt())
    psr = probabilistic_sharpe(
        sharpe_ratio=sr,
        n_returns=len(returns),
        skew=skew,
        excess_kurtosis=kurt,
        benchmark_sharpe=0.0,
        trading_days=trading_days,
    )

    trial_sharpes = trials["sharpe"].dropna().tolist() if not trials.empty else []
    n_trials = max(len(trial_sharpes), 1)
    sr_var = float(np.var(trial_sharpes, ddof=1)) if len(trial_sharpes) >= 2 else 0.0
    sr_star = expected_max_sharpe(n_trials, sr_var)
    dsr = probabilistic_sharpe(
        sharpe_ratio=sr,
        n_returns=len(returns),
        skew=skew,
        excess_kurtosis=kurt,
        benchmark_sharpe=sr_star,
        trading_days=trading_days,
    )

    return {
        "sharpe": float(sr) if not pd.isna(sr) else float("nan"),
        "psr": psr,
        "dsr": dsr,
        "n_trials": n_trials,
        "expected_max_sharpe": sr_star,
    }


def block_bootstrap_ci(
    total: pd.Series,
    metric_fn=sharpe,
    block_size: int = 20,
    n_boot: int = 1000,
    confidence: float = 0.95,
    seed: int = 42,
) -> dict:
    """Circular block bootstrap confidence interval for any equity-curve metric.

    Preserves short-term autocorrelation and volatility clustering by resampling
    contiguous blocks of daily returns of length `block_size`.
    """
    if len(total) < 2:
        raise ValueError("Need at least 2 days of equity values")
    if block_size < 1:
        raise ValueError("block_size must be at least 1")
    if n_boot < 1:
        raise ValueError("n_boot must be at least 1")
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")

    returns = daily_returns(total).to_numpy(dtype=float)
    n_ret = len(returns)
    observed = float(metric_fn(total))

    effective_block = min(block_size, n_ret)
    n_blocks = math.ceil(n_ret / effective_block)
    rng = np.random.default_rng(seed)

    starts = rng.integers(0, n_ret, size=(n_boot, n_blocks))
    offsets = np.arange(effective_block)
    indices = ((starts[:, :, None] + offsets[None, None, :]) % n_ret).reshape(
        n_boot, n_blocks * effective_block
    )[:, :n_ret]

    boot_returns = returns[indices]
    start_value = float(total.iloc[0])
    growth = np.cumprod(1.0 + boot_returns, axis=1)

    curves = np.empty((n_boot, n_ret + 1), dtype=float)
    curves[:, 0] = start_value
    curves[:, 1:] = start_value * growth

    idx = total.index
    samples = np.array([metric_fn(pd.Series(row, index=idx)) for row in curves], dtype=float)
    valid = samples[~np.isnan(samples)]

    if len(valid) == 0:
        low, high = float("nan"), float("nan")
    else:
        alpha = (1.0 - confidence) / 2.0
        low = float(np.quantile(valid, alpha))
        high = float(np.quantile(valid, 1.0 - alpha))

    return {
        "observed": observed,
        "low": low,
        "high": high,
        "confidence": confidence,
        "n_boot": n_boot,
        "block_size": effective_block,
    }
