import pandas as pd

from stocksense.engine.costs import Costs
from stocksense.product.longterm import lump_sum


def table(prices, splits, dividends):
    days = pd.bdate_range("2024-01-01", periods=len(prices))
    return pd.DataFrame({"price": prices, "split": splits, "dividend": dividends}, index=days)


def test_bonus():
    data = table([100.0, 50.0], [0, 2], [0, 0])
    assert lump_sum(data, 1000, Costs.none()).iloc[-1] == 1000


def test_dividend():
    data = table([100.0, 100.0], [0, 0], [0, 5])
    assert lump_sum(data, 1000, Costs.none()).iloc[-1] == 1050