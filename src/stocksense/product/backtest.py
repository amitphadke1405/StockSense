import pandas as pd

from stocksense.data.data_handler import DataHandler
from stocksense.data.loader import load_prices, raw_file_path_for
from stocksense.data.updater import get_symbols
from stocksense.engine.costs import Costs
from stocksense.engine.engine import Engine
from stocksense.metrics.metrics import (
    cagr,
    drawdown,
    max_drawdown,
    sharpe,
    turnover,
    volatility,
)
from stocksense.reports.html_report import percent, rupees
from stocksense.strategies.buy_and_hold import BuyAndHold
from stocksense.strategies.mean_rev import MeanReversion
from stocksense.strategies.momentum import Momentum
from stocksense.strategies.moving_avg import MovingAverage
from stocksense.validation.candidates import candidates as default_candidates
from stocksense.validation.pbo import pbo_from_totals
from stocksense.validation.registry import TrialRegistry
from stocksense.validation.statistics import (
    block_bootstrap_ci,
    evaluate_from_registry,
    psr_from_total,
)

STRATEGY_NAMES = ("Buy and hold", "Moving average", "Momentum", "Mean reversion")


def available_symbols():
    return [symbol for symbol in get_symbols() if raw_file_path_for(symbol).exists()]


def _normalize_params(strategy_name, params):
    raw = params or {}
    if strategy_name == "Buy and hold":
        return {}
    if strategy_name == "Moving average":
        days = int(raw.get("days", 200))
        if days < 1:
            raise ValueError("Moving average days must be at least 1")
        return {"days": days}
    if strategy_name == "Momentum":
        lookback = int(raw.get("lookback", 252))
        skip = int(raw.get("skip", 21))
        if lookback < 1:
            raise ValueError("Momentum lookback must be at least 1")
        if skip < 0 or skip >= lookback:
            raise ValueError("Momentum skip must be >= 0 and less than lookback")
        return {"lookback": lookback, "skip": skip}
    if strategy_name == "Mean reversion":
        days = int(raw.get("days", 20))
        drop = float(raw.get("drop", 2.0))
        if days < 2:
            raise ValueError("Mean reversion days must be at least 2")
        if drop <= 0:
            raise ValueError("Mean reversion drop must be positive")
        return {"days": days, "drop": drop}
    raise ValueError(f"Unknown strategy: {strategy_name}")


def build_strategy(strategy_name, symbol, params=None):
    clean = _normalize_params(strategy_name, params)
    if strategy_name == "Buy and hold":
        return BuyAndHold(symbol)
    if strategy_name == "Moving average":
        return MovingAverage(symbol, days=clean["days"])
    if strategy_name == "Momentum":
        return Momentum(symbol, lookback=clean["lookback"], skip=clean["skip"])
    return MeanReversion(symbol, days=clean["days"], drop=clean["drop"])


def _summary_metrics(engine, table):
    total = table["total"]
    sr = sharpe(total)
    return {
        "final_value": float(total.iloc[-1]),
        "cagr": float(cagr(total)),
        "volatility": float(volatility(total)),
        "sharpe": float(sr) if not pd.isna(sr) else float("nan"),
        "max_drawdown": float(max_drawdown(total)),
        "turnover": float(turnover(engine.traded_value, total)),
        "trades": int(engine.trades_made),
        "costs_paid": float(engine.charges_paid),
        "time_invested": float((table["holdings"] > 0).mean()),
    }


def _skill_verdict(sr, dsr, ci_low):
    if pd.isna(sr) or sr <= 0:
        return "No edge"
    if not pd.isna(dsr) and dsr >= 0.95 and not pd.isna(ci_low) and ci_low > 0:
        return "Promising"
    if not pd.isna(dsr) and dsr >= 0.70:
        return "Uncertain"
    return "Not enough evidence"


def _compute_pbo(prices, symbol, strategy_total, cash, start, end, costs, n_slices):
    if len(strategy_total) - 1 < n_slices * 2:
        return None
    pool = {}
    for name, make in default_candidates(symbol).items():
        eng = Engine(make(), {symbol: DataHandler(prices)}, cash, start=start, end=end, costs=costs)
        pool[name] = eng.run()["total"]
    pool["Selected"] = strategy_total
    return pbo_from_totals(pool, n_slices=n_slices)["pbo"]


def run_backtest(
    symbol,
    strategy_name,
    params=None,
    cash=100000.0,
    start=None,
    end=None,
    costs=None,
    prices=None,
    registry_path="output/trials.csv",
    n_boot=500,
    n_slices=8,
    seed=42,
):
    if cash <= 0:
        raise ValueError("Starting cash must be positive")
    if start is not None and end is not None and pd.Timestamp(start) > pd.Timestamp(end):
        raise ValueError("Start date cannot be after end date")

    clean_params = _normalize_params(strategy_name, params)
    prices = load_prices(symbol) if prices is None else prices
    costs = Costs() if costs is None else costs

    strategy = build_strategy(strategy_name, symbol, clean_params)
    engine = Engine(strategy, {symbol: DataHandler(prices)}, cash, start=start, end=end, costs=costs)
    table = engine.run()
    if len(table) < 2:
        raise ValueError("Select at least 2 trading days to run a backtest")

    bench_engine = Engine(
        BuyAndHold(symbol),
        {symbol: DataHandler(prices)},
        cash,
        start=start,
        end=end,
        costs=costs,
    )
    bench_table = bench_engine.run()

    total = table["total"]
    bench_total = bench_table["total"]

    if registry_path is not None:
        registry = TrialRegistry(registry_path)
        registry.record("dashboard", symbol, strategy_name, engine, table, params=clean_params)
        stats = evaluate_from_registry(total, registry, symbol=symbol)
        trials_count = registry.count(symbol)
    else:
        sr = sharpe(total)
        psr = psr_from_total(total)
        stats = {
            "sharpe": float(sr) if not pd.isna(sr) else float("nan"),
            "psr": psr,
            "dsr": psr,
            "n_trials": 1,
            "expected_max_sharpe": 0.0,
        }
        trials_count = 1

    block = min(20, max((len(total) - 1) // 4, 2))
    ci = block_bootstrap_ci(total, metric_fn=sharpe, block_size=block, n_boot=n_boot, seed=seed)
    pbo = _compute_pbo(prices, symbol, total, cash, start, end, costs, n_slices)

    trades_df = pd.DataFrame(engine.trades)
    strat_metrics = _summary_metrics(engine, table)
    bench_metrics = _summary_metrics(bench_engine, bench_table)
    verdict = _skill_verdict(stats["sharpe"], stats["dsr"], ci["low"])

    return {
        "symbol": symbol,
        "strategy_name": strategy_name,
        "params": clean_params,
        "start": total.index[0],
        "end": total.index[-1],
        "strategy_metrics": strat_metrics,
        "benchmark_metrics": bench_metrics,
        "strategy_equity": total,
        "benchmark_equity": bench_total,
        "strategy_drawdown": drawdown(total),
        "benchmark_drawdown": drawdown(bench_total),
        "trades": trades_df,
        "trials_count": trials_count,
        "psr": stats["psr"],
        "dsr": stats["dsr"],
        "expected_max_sharpe": stats["expected_max_sharpe"],
        "ci_low": ci["low"],
        "ci_high": ci["high"],
        "pbo": pbo,
        "verdict": verdict,
    }


def _fmt_num(value, digits=2):
    return "n/a" if value is None or pd.isna(value) else f"{value:.{digits}f}"


def comparison_table(result):
    strat = result["strategy_metrics"]
    bench = result["benchmark_metrics"]
    rows = [
        ("Final value", rupees(strat["final_value"]), rupees(bench["final_value"])),
        ("CAGR", percent(strat["cagr"]), percent(bench["cagr"])),
        ("Volatility", percent(strat["volatility"]), percent(bench["volatility"])),
        ("Sharpe", _fmt_num(strat["sharpe"]), _fmt_num(bench["sharpe"])),
        ("Max drawdown", percent(strat["max_drawdown"]), percent(bench["max_drawdown"])),
        ("Turnover", _fmt_num(strat["turnover"]), _fmt_num(bench["turnover"])),
        ("Trades", str(strat["trades"]), str(bench["trades"])),
        ("Costs paid", rupees(strat["costs_paid"]), rupees(bench["costs_paid"])),
        ("Time invested", f"{strat['time_invested']:.0%}", f"{bench['time_invested']:.0%}"),
    ]
    selected_col = f"Selected ({result['strategy_name']})"
    return pd.DataFrame(rows, columns=["Metric", selected_col, "Buy and hold (benchmark)"])
