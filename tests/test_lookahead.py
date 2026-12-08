import pandas as pd
import pytest

from stocksense.data.data_handler import DataHandler, FutureDataError, HandlerView
from stocksense.engine.costs import Costs
from stocksense.engine.engine import Engine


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


class PeekByDate:
    def __init__(self, symbol):
        self.symbol = symbol

    def decide(self, handlers, portfolio):
        handler = handlers[self.symbol]
        today = handler.latest_prices()
        tomorrow = handler.get_prices_on(today.name + pd.offsets.BDay(1))
        rising = tomorrow["close_price"] > today["close_price"]
        return {self.symbol: 1.0 if rising else 0.0}


class PeekByClock:
    def __init__(self, symbol):
        self.symbol = symbol

    def decide(self, handlers, portfolio):
        handler = handlers[self.symbol]
        today = handler.latest_prices()
        handler.set_today(today.name + pd.offsets.BDay(1))
        tomorrow = handler.latest_prices()
        rising = tomorrow["close_price"] > today["close_price"]
        return {self.symbol: 1.0 if rising else 0.0}


def run(strategy):
    closes = [10, 12, 9, 13, 8, 14, 7, 15, 6, 16]
    handlers = {"AAA.NS": DataHandler(fake_prices(closes))}
    return Engine(strategy, handlers, 100000, costs=Costs.none()).run()


def test_cannot_ask_for_tomorrow():
    with pytest.raises(FutureDataError):
        run(PeekByDate("AAA.NS"))


def test_cannot_move_the_clock():
    with pytest.raises((AttributeError, FutureDataError)):
        run(PeekByClock("AAA.NS"))

def test_view_hides_future_days():
    handler = DataHandler(fake_prices([10, 12, 9, 13, 8]))
    handler.set_today(handler.trading_days()[2])
    view = HandlerView(handler)
    assert len(view.trading_days()) == 3
    assert not hasattr(view, "set_today")

class FreeShares:
    def __init__(self, symbol):
        self.symbol = symbol

    def decide(self, handlers, portfolio):
        portfolio.buy(self.symbol, 1000, 1.0)
        return None


def test_cannot_trade_directly():
    with pytest.raises(AttributeError):
        run(FreeShares("AAA.NS"))