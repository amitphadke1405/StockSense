import pandas as pd
import pytest

from stocksense.strategies.momentum import Momentum
from stocksense.data.data_handler import DataHandler
from stocksense.engine.costs import Costs
from stocksense.engine.engine import Engine
from stocksense.strategies.moving_avg import MovingAverage
from stocksense.strategies.mean_rev import MeanReversion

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


# Run moving average with a 3 day average and no costs, return the engine and its table
def run(closes):
    handlers = {"AAA.NS": DataHandler(fake_prices(closes))}
    engine = Engine(MovingAverage("AAA.NS", days=3), handlers, 100000, costs=Costs.none())
    return engine, engine.run()


def test_buys_and_sells():
    closes = [10, 10, 10, 12, 8, 8, 8, 15, 15]
    engine, result = run(closes)
    # the buy decided on day 4 only shows up on day 5, at the day 5 price
    assert list(result["holdings"]) == pytest.approx([0, 0, 0, 0, 100000, 0, 0, 0, 99990])
    assert engine.trades_made == 3
    assert [t["side"] for t in engine.trades] == ["buy", "sell", "buy"]
    assert [t["shares"] for t in engine.trades] == [12500, 12500, 6666]
    assert len(engine.trades) == engine.trades_made


def test_one_buy_in_uptrend():
    # price keeps rising, so we buy once and then just hold
    engine, result = run([10, 11, 12, 13, 14, 15])
    assert engine.trades_made == 1
    assert result["holdings"].iloc[-1] > 0


def test_short_history():
    # only 2 days of prices, not enough for a 3 day average
    engine, result = run([10, 20])
    assert engine.trades_made == 0
    assert result["total"].iloc[-1] == pytest.approx(100000)

# momentum with a 4 day lookback and no costs, return the engine and its table
def run_mom(closes, skip):
    handlers = {"AAA.NS": DataHandler(fake_prices(closes))}
    engine = Engine(Momentum("AAA.NS", lookback=4, skip=skip), handlers, 100000, costs=Costs.none())
    return engine, engine.run()


def test_momentum():
    closes = [10, 10, 10, 10, 10, 12, 12, 12, 8, 8, 8, 8]
    engine, result = run_mom(closes, skip=1)
    assert list(result["holdings"]) == pytest.approx([0, 0, 0, 0, 0, 0, 0, 99996, 66664, 66664, 0, 0])
    assert engine.trades_made == 2


def test_momentum_no_skip():
    # without skipping a day the signal comes one day earlier at both ends
    closes = [10, 10, 10, 10, 10, 12, 12, 12, 8, 8, 8, 8]
    engine, result = run_mom(closes, skip=0)
    assert list(result["holdings"]) == pytest.approx([0, 0, 0, 0, 0, 0, 99996, 99996, 66664, 0, 0, 0])


def test_momentum_short_history():
    # lookback 4 needs 5 days of prices, we only have 4
    engine, result = run_mom([10, 20, 30, 40], skip=1)
    assert engine.trades_made == 0

# mean reversion with a 5 day average and a 1 standard deviation drop, no costs
def run_rev(closes):
    handlers = {"AAA.NS": DataHandler(fake_prices(closes))}
    engine = Engine(MeanReversion("AAA.NS", days=5, drop=1), handlers, 100000, costs=Costs.none())
    return engine, engine.run()


def test_mean_reversion():
    # day 5: prices 12 11 11 9 7 have average 10 and spread 2, so 7 is 1.5 spreads below, buy
    # day 7: price 9 is back above the average of 8.8, sell
    engine, result = run_rev([12, 11, 11, 9, 7, 8, 9, 10])
    assert list(result["holdings"]) == pytest.approx([0, 0, 0, 0, 0, 100000, 112500, 0])
    assert result["total"].iloc[-1] == pytest.approx(125000)
    assert engine.trades_made == 2


def test_mean_reversion_flat():
    # prices never move, so there is no spread and no trade
    engine, result = run_rev([10] * 8)
    assert engine.trades_made == 0


def test_mean_reversion_short():
    # only 4 days of prices, not enough for a 5 day average
    engine, result = run_rev([12, 11, 11, 9])
    assert engine.trades_made == 0