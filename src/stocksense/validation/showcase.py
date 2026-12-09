import numpy as np
import pandas as pd

from stocksense.data.data_handler import DataHandler
from stocksense.engine.engine import Engine
from stocksense.metrics.metrics import cagr, max_drawdown, sharpe
from stocksense.validation.pbo import pbo_from_totals
from stocksense.validation.registry import TrialRegistry
from stocksense.validation.statistics import (
    block_bootstrap_ci,
    deflated_sharpe,
    expected_max_sharpe,
    psr_from_total,
)


class RandomStrategy:
    """Meaningless random-timing strategy used to demonstrate multiple-testing luck."""

    def __init__(self, symbol: str, seed: int, switch_prob: float = 0.03, target_prob: float = 0.5):
        self.symbol = symbol
        self.rng = np.random.default_rng(seed)
        self.switch_prob = switch_prob
        self.target_prob = target_prob
        self.in_market = None

    def decide(self, handlers, portfolio):
        if self.in_market is None:
            self.in_market = bool(self.rng.random() < self.target_prob)
            return {self.symbol: 1.0 if self.in_market else 0.0}

        if self.rng.random() < self.switch_prob:
            next_state = bool(self.rng.random() < self.target_prob)
            if next_state != self.in_market:
                self.in_market = next_state
                return {self.symbol: 1.0 if self.in_market else 0.0}
        return None


def run_overfitting_showcase(
    prices: pd.DataFrame,
    symbol: str,
    n_strategies: int = 200,
    cash: float = 100000.0,
    costs=None,
    n_slices: int = 8,
    n_boot: int = 500,
    seed: int = 42,
    registry_path: str | None = None,
) -> dict:
    """Test `n_strategies` random strategies and check whether DSR and PBO flag the winner."""
    if n_strategies < 2:
        raise ValueError("n_strategies must be at least 2")

    master_rng = np.random.default_rng(seed)
    registry = TrialRegistry(registry_path) if registry_path is not None else None

    totals = {}
    sharpes = {}
    cagrs = {}
    drawdowns = {}

    for i in range(n_strategies):
        name = f"Random_{i:03d}"
        switch_prob = float(master_rng.uniform(0.01, 0.08))
        target_prob = float(master_rng.uniform(0.3, 0.7))
        strategy = RandomStrategy(symbol, seed=seed + i + 1, switch_prob=switch_prob, target_prob=target_prob)

        engine = Engine(strategy, {symbol: DataHandler(prices)}, cash, costs=costs)
        table = engine.run()
        total = table["total"]

        if registry is not None:
            registry.record(
                "showcase",
                symbol,
                name,
                engine,
                table,
                params={"seed": seed + i + 1, "switch_prob": round(switch_prob, 4)},
            )

        totals[name] = total
        sr = sharpe(total)
        sharpes[name] = float(sr) if not pd.isna(sr) else float("-inf")
        cagrs[name] = float(cagr(total))
        drawdowns[name] = float(max_drawdown(total))

    winner = max(sharpes, key=sharpes.get)
    winner_total = totals[winner]
    winner_returns = winner_total.pct_change().dropna()
    valid_sharpes = [v for v in sharpes.values() if v != float("-inf")]

    psr = psr_from_total(winner_total)
    sr_var = float(np.var(valid_sharpes, ddof=1)) if len(valid_sharpes) >= 2 else 0.0
    sr_star = expected_max_sharpe(len(valid_sharpes), sr_var)
    dsr = deflated_sharpe(
        sharpe_ratio=sharpes[winner],
        n_returns=len(winner_returns),
        trial_sharpes=valid_sharpes,
        skew=winner_returns.skew(),
        excess_kurtosis=winner_returns.kurt(),
    )
    ci = block_bootstrap_ci(winner_total, metric_fn=sharpe, block_size=20, n_boot=n_boot, seed=seed)
    pbo_result = pbo_from_totals(totals, n_slices=n_slices)

    flagged = bool(dsr < 0.95 or pbo_result["pbo"] >= 0.5)

    return {
        "symbol": symbol,
        "n_strategies": n_strategies,
        "winner": winner,
        "winner_sharpe": sharpes[winner],
        "winner_cagr": cagrs[winner],
        "winner_max_drawdown": drawdowns[winner],
        "psr": psr,
        "expected_max_sharpe": sr_star,
        "dsr": dsr,
        "bootstrap_ci": ci,
        "pbo": pbo_result["pbo"],
        "prob_oos_loss": pbo_result["prob_oos_loss"],
        "mean_is_winner_sharpe": pbo_result["mean_is_winner_sharpe"],
        "mean_oos_winner_sharpe": pbo_result["mean_oos_winner_sharpe"],
        "flagged_as_luck": flagged,
    }
