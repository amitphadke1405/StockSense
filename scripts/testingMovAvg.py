from stocksense.data.data_handler import DataHandler
from stocksense.engine.engine import Engine
from stocksense.metrics.metrics import cagr, max_drawdown, sharpe
from stocksense.strategies.buy_and_hold import BuyAndHold
from stocksense.strategies.moving_avg import MovingAverage
from stocksense.strategies.momentum import Momentum
from stocksense.strategies.mean_rev import MeanReversion
symbol = "RELIANCE.NS"
strategies = [("buy and hold", BuyAndHold(symbol)), ("200 day average", MovingAverage(symbol)), ("12-1 momentum", Momentum(symbol)), ("mean reversion", MeanReversion(symbol))]


for name, strategy in strategies:
    # both start in 2011 so the average has a year of history before day one
    engine = Engine(strategy, {symbol: DataHandler.for_stock(symbol)}, 100000, start="2011-03-01")
    total = engine.run()["total"]
    print(name, round(total.iloc[-1]), f"cagr {cagr(total):.1%}", f"worst fall {max_drawdown(total):.1%}", f"sharpe {sharpe(total):.2f}", "trades", engine.trades_made)