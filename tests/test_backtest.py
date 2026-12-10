import numpy as np
import pandas as pd
import pytest

from stocksense.engine.costs import Costs
from stocksense.product.backtest import (
    available_symbols,
    build_strategy,
    comparison_table,
    run_backtest,
)


def make_prices(closes):
    days = pd.bdate_range("2024-01-01", periods=len(closes))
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


def test_buy_and_hold_exact_hand_computed_numbers(tmp_path):
    # Cash 100000, BuyAndHold fills at day 2 open (110):
    # 909 shares bought for 99990, 10 cash left.
    # Day 3: 909 * 99 + 10 = 90001 -> drawdown = 90001 / 100000 - 1 = -0.09999.
    # Day 5: 909 * 150 + 10 = 136360.
    prices = make_prices([100, 110, 99, 120, 150])
    result = run_backtest(
        symbol="AAA.NS",
        strategy_name="Buy and hold",
        cash=100000.0,
        costs=Costs.none(),
        prices=prices,
        registry_path=str(tmp_path / "trials.csv"),
    )

    strat = result["strategy_metrics"]
    bench = result["benchmark_metrics"]

    assert strat["final_value"] == pytest.approx(136360.0)
    assert bench["final_value"] == pytest.approx(136360.0)
    assert strat["max_drawdown"] == pytest.approx(-0.09999)
    assert strat["trades"] == 1
    assert strat["costs_paid"] == pytest.approx(0.0)
    assert result["strategy_equity"].tolist() == pytest.approx(
        [100000.0, 100000.0, 90001.0, 109090.0, 136360.0]
    )
    assert len(result["trades"]) == 1
    assert result["trades"].iloc[0]["shares"] == 909
    assert result["trades"].iloc[0]["price"] == pytest.approx(110.0)


def test_broker_costs_reduce_final_value(tmp_path):
    prices = make_prices([100, 110, 99, 120, 150])
    free = run_backtest(
        symbol="AAA.NS",
        strategy_name="Buy and hold",
        costs=Costs.none(),
        prices=prices,
        registry_path=str(tmp_path / "free.csv"),
    )
    paid = run_backtest(
        symbol="AAA.NS",
        strategy_name="Buy and hold",
        costs=Costs(brokerage_pct=0.5, dp_charge=25.0, slippage_pct=0.2),
        prices=prices,
        registry_path=str(tmp_path / "paid.csv"),
    )

    assert paid["strategy_metrics"]["final_value"] < free["strategy_metrics"]["final_value"]
    assert paid["strategy_metrics"]["costs_paid"] > 0.0


def test_trials_count_and_skill_or_luck_panel(tmp_path):
    rng = np.random.default_rng(10)
    closes = 100.0 * np.cumprod(1.0 + rng.normal(0.0005, 0.015, size=120))
    prices = make_prices(closes)
    reg_path = str(tmp_path / "trials.csv")

    r1 = run_backtest(
        symbol="AAA.NS",
        strategy_name="Moving average",
        params={"days": 10},
        prices=prices,
        n_boot=200,
        n_slices=4,
        registry_path=reg_path,
    )
    assert r1["trials_count"] == 1
    assert 0.0 <= r1["pbo"] <= 1.0
    assert 0.0 <= r1["psr"] <= 1.0
    assert 0.0 <= r1["dsr"] <= 1.0
    assert r1["verdict"] in {"Promising", "Uncertain", "Not enough evidence", "No edge"}

    r2 = run_backtest(
        symbol="AAA.NS",
        strategy_name="Moving average",
        params={"days": 20},
        prices=prices,
        n_boot=200,
        n_slices=4,
        registry_path=reg_path,
    )
    assert r2["trials_count"] == 2

    # Repeating the exact same settings does not increase unique trial count
    r3 = run_backtest(
        symbol="AAA.NS",
        strategy_name="Moving average",
        params={"days": 20},
        prices=prices,
        n_boot=200,
        n_slices=4,
        registry_path=reg_path,
    )
    assert r3["trials_count"] == 2


def test_invalid_inputs_raise(tmp_path):
    prices = make_prices([100, 101, 102, 103])
    with pytest.raises(ValueError):
        build_strategy("Unknown", "AAA.NS")
    with pytest.raises(ValueError):
        build_strategy("Moving average", "AAA.NS", {"days": 0})
    with pytest.raises(ValueError):
        build_strategy("Momentum", "AAA.NS", {"lookback": 10, "skip": 10})
    with pytest.raises(ValueError):
        build_strategy("Mean reversion", "AAA.NS", {"days": 1, "drop": 2.0})
    with pytest.raises(ValueError):
        run_backtest(
            symbol="AAA.NS",
            strategy_name="Buy and hold",
            cash=0,
            prices=prices,
            registry_path=str(tmp_path / "t.csv"),
        )
    with pytest.raises(ValueError):
        run_backtest(
            symbol="AAA.NS",
            strategy_name="Buy and hold",
            start="2024-01-04",
            end="2024-01-02",
            prices=prices,
            registry_path=str(tmp_path / "t.csv"),
        )


def test_available_symbols_lists_local_universe():
    symbols = available_symbols()
    assert "RELIANCE.NS" in symbols
    assert "^NSEI" in symbols


def test_comparison_table_has_unique_columns_for_buy_and_hold(tmp_path):
    prices = make_prices([100, 110, 99, 120, 150])
    result = run_backtest(
        symbol="AAA.NS",
        strategy_name="Buy and hold",
        cash=100000.0,
        costs=Costs.none(),
        prices=prices,
        registry_path=str(tmp_path / "trials.csv"),
    )
    table = comparison_table(result)
    assert table.columns.is_unique
    assert len(table.columns) == 3
    assert table.loc[table["Metric"] == "Final value"].iloc[0, 1] == "₹1,36,360"
    assert table.loc[table["Metric"] == "Final value"].iloc[0, 2] == "₹1,36,360"
