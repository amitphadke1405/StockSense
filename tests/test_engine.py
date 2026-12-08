import pandas as pd
import pytest

from stocksense.data.data_handler import DataHandler
from stocksense.engine.costs import Costs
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
def run(closes, costs=None, **dates):
    handlers = {"AAA.NS": DataHandler(fake_prices(closes))}
    engine = Engine(BuyAndHold("AAA.NS"), handlers, 100000, costs=costs, **dates)
    return engine.run()


def test_final_value():
    # no costs. we buy at the day 2 price of 110, so 909 whole shares (99990 spent, 10 left)
    # 909 shares * 150 + 10 cash = 136360
    result = run([100, 110, 99, 120, 150], costs=Costs.none())
    assert result["total"].iloc[-1] == pytest.approx(136360)


def test_whole_shares():
    result = run([100, 110, 99, 120, 150], costs=Costs.none())
    assert result["cash"].iloc[-1] == pytest.approx(10)


def test_costs_lower_value():
    prices = [100, 110, 99, 120, 150]
    free = run(prices, costs=Costs.none())["total"].iloc[-1]
    paid = run(prices)["total"].iloc[-1]
    assert paid < free


def test_day_one():
    # the strategy decides on day 1, but nothing is bought yet
    result = run([100, 110, 99, 120, 150])
    assert result["total"].iloc[0] == pytest.approx(100000)
    assert result["holdings"].iloc[0] == 0


def test_next_day():
    # the order from day 1 is traded on day 2
    result = run([100, 110, 99, 120, 150])
    assert result["holdings"].iloc[1] > 0


def test_cash_plus_holdings():
    result = run([100, 110, 99, 120, 150])
    gap = result["cash"] + result["holdings"] - result["total"]
    assert gap.abs().max() < 0.001


def test_dates():
    closes = [100 + n for n in range(10)]
    days = DataHandler(fake_prices(closes)).trading_days()
    result = run(closes, start=days[3], end=days[6])
    assert len(result) == 4

def test_traded_value():
    handlers = {"AAA.NS": DataHandler(fake_prices([100, 110, 99, 120, 150]))}
    engine = Engine(BuyAndHold("AAA.NS"), handlers, 100000, costs=Costs.none())
    engine.run()
    # one buy of 909 shares at 110
    assert engine.traded_value == pytest.approx(99990)

def test_trade_log():
    handlers = {"AAA.NS": DataHandler(fake_prices([100, 110, 99, 120, 150]))}
    engine = Engine(BuyAndHold("AAA.NS"), handlers, 100000, costs=Costs.none())
    engine.run()
    assert len(engine.trades) == 1
    trade = engine.trades[0]
    assert trade["side"] == "buy"
    assert trade["shares"] == 909
    assert trade["price"] == pytest.approx(110)
    assert trade["date"] == pd.Timestamp("2024-01-02")