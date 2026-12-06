# audit.py - checks the strategies for bugs on real data: costs, time invested, and the engine's accounting
from stocksense.data.data_handler import DataHandler
from stocksense.data.loader import load_prices
from stocksense.engine.costs import Costs
from stocksense.engine.engine import Engine
from stocksense.metrics.metrics import cagr
from stocksense.strategies.buy_and_hold import BuyAndHold
from stocksense.strategies.mean_rev import MeanReversion
from stocksense.strategies.momentum import Momentum
from stocksense.strategies.moving_avg import MovingAverage

symbol = "RELIANCE.NS"
start = "2011-03-01"
names = ["buy and hold", "200 day average", "12-1 momentum", "mean reversion"]


# fresh strategy objects every time, because some of them remember what they did
def fresh():
    return [BuyAndHold(symbol), MovingAverage(symbol), Momentum(symbol), MeanReversion(symbol)]


def run(strategy, costs):
    handlers = {symbol: DataHandler.for_stock(symbol)}
    engine = Engine(strategy, handlers, 100000, start=start, costs=costs)
    return engine, engine.run()


# the stock's own move from one open to the next open, using the engine's open price rule
prices = load_prices(symbol)
opens = prices["open_price"] * prices["adjusted_close_price"] / prices["close_price"]
open_move = opens.shift(-1) / opens - 1

for n in range(4):
    engine, real = run(fresh()[n], None)
    _, free = run(fresh()[n], Costs.none())

    # a position held at the end of a day is held until the next open
    held = free["holdings"] > 0
    move = open_move.reindex(free.index)[held].dropna()
    expected = 100000 * (1 + move).prod()
    check = free["total"].iloc[-1] / expected

    print(
        f"{names[n]:16} real {real['total'].iloc[-1]:>8.0f}  free {free['total'].iloc[-1]:>8.0f}  "
        f"cagr {cagr(real['total']):.1%} to {cagr(free['total']):.1%}  "
        f"invested {held.mean():.0%}  trades {engine.trades_made}  costs paid {engine.charges_paid:.0f}  check {check:.3f}"
    )