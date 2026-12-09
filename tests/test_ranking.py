import numpy as np
import pandas as pd
import pytest

from stocksense.engine.costs import Costs
from stocksense.product.ranking import rank_strategies
from stocksense.strategies.buy_and_hold import BuyAndHold
from stocksense.strategies.moving_avg import MovingAverage


class AlwaysCash:
    def decide(self, handlers, portfolio):
        return None


class AlwaysFlip:
    def __init__(self, symbol):
        self.symbol = symbol
        self.in_market = False

    def decide(self, handlers, portfolio):
        self.in_market = not self.in_market
        return {self.symbol: 1.0 if self.in_market else 0.0}


def make_prices(closes):
    days = pd.bdate_range("2022-01-01", periods=len(closes))
    return pd.DataFrame(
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


def test_ranks_by_out_of_sample_sharpe(tmp_path):
    # First 100 days choppy flat; last 80 days (OOS) steady uptrend -> BuyAndHold wins OOS
    rng = np.random.default_rng(1)
    is_part = 100.0 * np.cumprod(1.0 + rng.normal(0.0, 0.02, size=100))
    oos_part = is_part[-1] * np.cumprod(1.0 + np.full(80, 0.005))
    prices = make_prices(np.concatenate([is_part, oos_part]))

    factories = {
        "Buy and hold": lambda: BuyAndHold("AAA.NS"),
        "Cash": lambda: AlwaysCash(),
        "Flipper": lambda: AlwaysFlip("AAA.NS"),
    }
    result = rank_strategies(
        prices,
        "AAA.NS",
        strategy_factories=factories,
        costs=Costs.none(),
        warmup_days=20,
        oos_fraction=0.4,
        n_slices=4,
        n_boot=200,
        registry_path=str(tmp_path / "trials.csv"),
    )

    table = result["table"]
    assert table.iloc[0]["strategy"] == "Buy and hold"
    assert table.iloc[-1]["strategy"] == "Cash"
    assert pd.isna(table.iloc[-1]["oos_sharpe"])
    assert table.iloc[-1]["verdict"] == "No OOS edge"


def test_noisy_market_triggers_luck_warnings(tmp_path):
    rng = np.random.default_rng(12)
    closes = 100.0 * np.cumprod(1.0 + rng.normal(0.0, 0.015, size=240))
    prices = make_prices(closes)

    factories = {
        "Buy and hold": lambda: BuyAndHold("AAA.NS"),
        "MA 10": lambda: MovingAverage("AAA.NS", days=10),
        "MA 20": lambda: MovingAverage("AAA.NS", days=20),
        "MA 40": lambda: MovingAverage("AAA.NS", days=40),
    }
    result = rank_strategies(
        prices,
        "AAA.NS",
        strategy_factories=factories,
        warmup_days=50,
        oos_fraction=0.4,
        n_slices=4,
        n_boot=200,
        registry_path=str(tmp_path / "trials.csv"),
    )

    top = result["table"].iloc[0]
    assert top["verdict"] != "Promising"
    assert top["warnings"] != "None"


def test_short_history_raises(tmp_path):
    prices = make_prices([100 + i for i in range(50)])
    with pytest.raises(ValueError):
        rank_strategies(
            prices,
            "AAA.NS",
            warmup_days=40,
            registry_path=str(tmp_path / "trials.csv"),
        )
