import sys
from pathlib import Path

from stocksense.data.data_handler import DataHandler
from stocksense.engine.engine import Engine
from stocksense.reports.html_report import make_report
from stocksense.strategies.buy_and_hold import BuyAndHold
from stocksense.strategies.mean_rev import MeanReversion
from stocksense.strategies.momentum import Momentum
from stocksense.strategies.moving_avg import MovingAverage
from stocksense.validation.registry import TrialRegistry

symbol = sys.argv[1] if len(sys.argv) > 1 else "RELIANCE.NS"

days = DataHandler.for_stock(symbol).trading_days()
if len(days) <= 260:
    raise SystemExit(f"{symbol} has only {len(days)} days of data, need more than 260")
start = days[260]

strategies = [
    ("Buy and hold", BuyAndHold(symbol)),
    ("200 day average", MovingAverage(symbol)),
    ("12-1 momentum", Momentum(symbol)),
    ("Mean reversion", MeanReversion(symbol)),
]

registry = TrialRegistry()

runs = []
for name, strategy in strategies:
    engine = Engine(strategy, {symbol: DataHandler.for_stock(symbol)}, 100000, start=start)
    table = engine.run()
    registry.record("report", symbol, name, engine, table)
    runs.append((name, engine, table))

file_name = symbol.replace(".NS", "").lower()
Path("output").mkdir(exist_ok=True)
path = f"output/{file_name}_report.html"
make_report(runs, f"{symbol} strategy comparison", path)
print("saved", path)

print(registry.count(symbol), "strategy variants tried on", symbol, "so far")