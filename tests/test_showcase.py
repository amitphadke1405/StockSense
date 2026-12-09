import numpy as np
import pandas as pd

from stocksense.engine.costs import Costs
from stocksense.validation.showcase import run_overfitting_showcase


def make_random_walk_prices(n_days=240, seed=7):
    rng = np.random.default_rng(seed)
    returns = rng.normal(0.0, 0.015, size=n_days)
    closes = 100.0 * np.cumprod(1.0 + returns)
    days = pd.bdate_range("2022-01-01", periods=n_days)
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


def test_showcase_flags_lucky_random_winner(tmp_path):
    prices = make_random_walk_prices(n_days=240, seed=19)
    registry_path = tmp_path / "showcase_trials.csv"

    result = run_overfitting_showcase(
        prices,
        "AAA.NS",
        n_strategies=30,
        costs=Costs.none(),
        n_slices=6,
        n_boot=200,
        seed=42,
        registry_path=str(registry_path),
    )

    assert result["n_strategies"] == 30
    assert result["dsr"] < result["psr"]
    assert result["flagged_as_luck"] is True
    assert registry_path.exists()
    assert len(pd.read_csv(registry_path)) == 30
