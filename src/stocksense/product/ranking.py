import numpy as np
import pandas as pd

from stocksense.data.data_handler import DataHandler
from stocksense.engine.engine import Engine
from stocksense.metrics.metrics import cagr, max_drawdown, sharpe
from stocksense.validation.candidates import candidates as default_candidates
from stocksense.validation.pbo import pbo_from_totals
from stocksense.validation.registry import TrialRegistry
from stocksense.validation.statistics import block_bootstrap_ci, deflated_sharpe, psr_from_total


def _count_oos_trades(trades, oos_start):
    return sum(1 for trade in trades if pd.Timestamp(trade["date"]) >= oos_start)


def _build_warnings(name, is_sharpe, oos_sharpe, dsr, ci_low, total_trades, oos_trades, n_trials):
    warnings = []
    holding_only = "buy and hold" in name.lower()

    if total_trades == 0:
        warnings.append("Never traded")
    elif oos_trades == 0 and not holding_only:
        warnings.append("No trades in out-of-sample window")
    elif total_trades < 5 and not holding_only:
        warnings.append(f"Low trade count ({total_trades} total)")

    if pd.isna(oos_sharpe) or oos_sharpe <= 0:
        warnings.append("Non-positive out-of-sample Sharpe")
    if pd.isna(dsr) or dsr < 0.95:
        dsr_text = "n/a" if pd.isna(dsr) else f"{dsr:.0%}"
        warnings.append(f"Low DSR ({dsr_text} across {n_trials} trials)")
    if pd.isna(ci_low) or ci_low <= 0:
        warnings.append("95% Sharpe CI includes zero")

    if not pd.isna(is_sharpe) and not pd.isna(oos_sharpe):
        if is_sharpe > 0.5 and oos_sharpe < is_sharpe * 0.5:
            warnings.append("Large IS-to-OOS Sharpe drop")
        if oos_sharpe > 0.5 and is_sharpe < oos_sharpe * 0.5:
            warnings.append("Much better recently than before")
    return warnings


def _verdict(oos_sharpe, dsr, ci_low):
    if pd.isna(oos_sharpe) or oos_sharpe <= 0:
        return "No OOS edge"
    if not pd.isna(dsr) and dsr >= 0.95 and not pd.isna(ci_low) and ci_low > 0:
        return "Promising"
    if not pd.isna(dsr) and dsr >= 0.70:
        return "Uncertain"
    return "Not enough evidence"


# Runs every candidate from the first day, then compares them after a warm-up period.
# The days after the warm-up are split in time: the earlier part is "in-sample", the later part
# (oos_fraction of it) is the recent period the ranking is based on. The DSR accounts for the
# number of candidates tried, and PBO describes how reliable picking a winner from the group is.
def rank_strategies(
    prices,
    symbol,
    strategy_factories=None,
    cash=100000.0,
    costs=None,
    warmup_days=260,
    oos_fraction=0.35,
    n_slices=8,
    n_boot=500,
    seed=42,
    registry_path="output/trials.csv",
):
    if not 0.1 <= oos_fraction <= 0.8:
        raise ValueError("oos_fraction must be between 0.1 and 0.8")

    days = list(prices.index)
    min_post_warmup = max(n_slices * 2, 40)
    if len(days) <= warmup_days + min_post_warmup:
        raise ValueError(
            f"Need more than {warmup_days + min_post_warmup} trading days; got {len(days)}"
        )

    factories = strategy_factories if strategy_factories is not None else default_candidates(symbol)
    if len(factories) < 2:
        raise ValueError("Need at least 2 strategies to rank and check overfitting")

    eval_start = days[warmup_days]
    post_days = days[warmup_days:]
    split_idx = int(len(post_days) * (1.0 - oos_fraction))
    split_idx = max(20, min(split_idx, len(post_days) - max(20, n_slices)))
    is_end = post_days[split_idx - 1]
    oos_start = post_days[split_idx]

    registry = TrialRegistry(registry_path) if registry_path is not None else None

    runs = {}
    for name, make in factories.items():
        engine = Engine(make(), {symbol: DataHandler(prices)}, cash, start=days[0], costs=costs)
        table = engine.run()
        if registry is not None:
            registry.record("rank", symbol, name, engine, table)
        runs[name] = (engine, table)

    post_totals = {name: table["total"].loc[eval_start:] for name, (engine, table) in runs.items()}
    pbo_value = pbo_from_totals(post_totals, n_slices=n_slices)["pbo"]

    oos_sharpes = {}
    for name, (engine, table) in runs.items():
        oos_sharpes[name] = float(sharpe(table["total"].loc[oos_start:]))
    valid_oos_sharpes = [value for value in oos_sharpes.values() if not pd.isna(value)]

    n_trials = len(factories)
    if registry is not None:
        n_trials = max(n_trials, registry.count(symbol))

    rows = []
    for name, (engine, table) in runs.items():
        is_total = table["total"].loc[eval_start:is_end]
        oos_total = table["total"].loc[oos_start:]
        oos_returns = oos_total.pct_change().dropna()

        is_sr = float(sharpe(is_total))
        oos_sr = oos_sharpes[name]

        if pd.isna(oos_sr):
            dsr = float("nan")
        else:
            dsr = deflated_sharpe(
                sharpe_ratio=oos_sr,
                n_returns=len(oos_returns),
                trial_sharpes=valid_oos_sharpes if valid_oos_sharpes else [oos_sr],
                skew=oos_returns.skew(),
                excess_kurtosis=oos_returns.kurt(),
                n_trials=n_trials,
            )

        ci = block_bootstrap_ci(
            oos_total,
            metric_fn=sharpe,
            block_size=min(20, max(len(oos_returns) // 4, 2)),
            n_boot=n_boot,
            seed=seed,
        )
        oos_trades = _count_oos_trades(engine.trades, oos_start)
        warnings = _build_warnings(
            name=name,
            is_sharpe=is_sr,
            oos_sharpe=oos_sr,
            dsr=dsr,
            ci_low=ci["low"],
            total_trades=engine.trades_made,
            oos_trades=oos_trades,
            n_trials=n_trials,
        )

        rows.append(
            {
                "strategy": name,
                "oos_sharpe": oos_sr,
                "oos_cagr": float(cagr(oos_total)),
                "oos_max_drawdown": float(max_drawdown(oos_total)),
                "is_sharpe": is_sr,
                "psr": psr_from_total(oos_total),
                "dsr": dsr,
                "ci_low": ci["low"],
                "ci_high": ci["high"],
                "total_trades": engine.trades_made,
                "oos_trades": oos_trades,
                "costs_paid": engine.charges_paid,
                "verdict": _verdict(oos_sr, dsr, ci["low"]),
                "warnings": "; ".join(warnings) if warnings else "None",
            }
        )

    ranked = pd.DataFrame(rows)
    sort_values = ranked["oos_sharpe"].fillna(-np.inf)
    ranked = (
        ranked.assign(_sort=sort_values)
        .sort_values("_sort", ascending=False)
        .drop(columns=["_sort"])
        .reset_index(drop=True)
    )

    return {
        "symbol": symbol,
        "eval_start": eval_start,
        "is_end": is_end,
        "oos_start": oos_start,
        "oos_end": days[-1],
        "n_trials": n_trials,
        "pbo": pbo_value,
        "table": ranked,
    }