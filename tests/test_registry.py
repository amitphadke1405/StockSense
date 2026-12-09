import pandas as pd
import pytest

from stocksense.data.data_handler import DataHandler
from stocksense.engine.costs import Costs
from stocksense.engine.engine import Engine
from stocksense.strategies.buy_and_hold import BuyAndHold
from stocksense.validation.registry import TrialRegistry


def fake_prices(closes):
    days = pd.date_range("2024-01-01", periods=len(closes), freq="B")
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


def run(symbol="AAA.NS"):
    handlers = {symbol: DataHandler(fake_prices([100, 110, 99, 120, 150]))}
    engine = Engine(BuyAndHold(symbol), handlers, 100000, costs=Costs.none())
    return engine, engine.run()


def test_record_and_read(tmp_path):
    registry = TrialRegistry(tmp_path / "trials.csv")
    engine, table = run()
    registry.record("manual", "AAA.NS", "Buy and hold", engine, table)
    trials = registry.read()
    assert len(trials) == 1
    assert trials["final_value"].iloc[0] == pytest.approx(136360)
    assert trials["trades"].iloc[0] == 1
    assert trials["days"].iloc[0] == 5


def test_repeat_is_not_a_new_trial(tmp_path):
    registry = TrialRegistry(tmp_path / "trials.csv")
    engine, table = run()
    registry.record("manual", "AAA.NS", "Buy and hold", engine, table)
    registry.record("manual", "AAA.NS", "Buy and hold", engine, table)
    assert len(registry.read()) == 2
    assert registry.count() == 1


def test_different_settings_are_different_trials(tmp_path):
    registry = TrialRegistry(tmp_path / "trials.csv")
    engine, table = run()
    registry.record("manual", "AAA.NS", "Average", engine, table, {"days": 50})
    registry.record("manual", "AAA.NS", "Average", engine, table, {"days": 100})
    registry.record("manual", "AAA.NS", "Buy and hold", engine, table)
    assert registry.count() == 3


def test_settings_order_does_not_matter(tmp_path):
    registry = TrialRegistry(tmp_path / "trials.csv")
    engine, table = run()
    registry.record("manual", "AAA.NS", "Mix", engine, table, {"a": 1, "b": 2})
    registry.record("manual", "AAA.NS", "Mix", engine, table, {"b": 2, "a": 1})
    assert registry.count() == 1


def test_count_per_stock(tmp_path):
    registry = TrialRegistry(tmp_path / "trials.csv")
    engine, table = run("AAA.NS")
    registry.record("manual", "AAA.NS", "Buy and hold", engine, table)
    engine, table = run("BBB.NS")
    registry.record("manual", "BBB.NS", "Buy and hold", engine, table)
    assert registry.count("AAA.NS") == 1
    assert registry.count() == 2


def test_empty_registry(tmp_path):
    assert TrialRegistry(tmp_path / "none.csv").count() == 0