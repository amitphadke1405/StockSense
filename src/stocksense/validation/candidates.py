from stocksense.strategies.buy_and_hold import BuyAndHold
from stocksense.strategies.mean_rev import MeanReversion
from stocksense.strategies.momentum import Momentum
from stocksense.strategies.moving_avg import MovingAverage


def candidates(symbol):
    return {
        "Buy and hold": lambda: BuyAndHold(symbol),
        "Average 50": lambda: MovingAverage(symbol, days=50),
        "Average 100": lambda: MovingAverage(symbol, days=100),
        "Average 200": lambda: MovingAverage(symbol, days=200),
        "Momentum 126": lambda: Momentum(symbol, lookback=126),
        "Momentum 252": lambda: Momentum(symbol, lookback=252),
        "Reversion 1.5": lambda: MeanReversion(symbol, drop=1.5),
        "Reversion 2": lambda: MeanReversion(symbol, drop=2.0),
    }