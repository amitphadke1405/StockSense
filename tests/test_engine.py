import pandas as pd
import pytest

from stocksense.data.data_handler import DataHandler
from stocksense.engine.engine import Engine
from stocksense.strategies.buy_and_hold import BuyAndHold


# A tiny price table where open, high, low and close are all the same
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


# Run buy and hold on fake prices, starting with 100000 cash
def run(closes, **dates):
    handlers = {"AAA.NS": DataHandler(fake_prices(closes))}
    engine = Engine(BuyAndHold("AAA.NS"), handlers, 100000, **dates)
    return engine.run()


def test_final_value():
    result = run([100, 110, 99, 120, 150])
    # price went from 100 to 150, so 100000 should become 150000
    assert result["total"].iloc[-1] == pytest.approx(150000)


def test_day_one():
    result = run([100, 110, 99, 120, 150])
    assert result["total"].iloc[0] == pytest.approx(100000)


def test_cash_plus_holdings():
    result = run([100, 110, 99, 120, 150])
    gap = result["cash"] + result["holdings"] - result["total"]
    assert gap.abs().max() < 0.001


def test_dates():
    closes = [100 + n for n in range(10)]
    days = DataHandler(fake_prices(closes)).trading_days()
    result = run(closes, start=days[3], end=days[6])
    assert len(result) == 4