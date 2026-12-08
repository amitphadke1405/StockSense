from stocksense.data.data_handler import DataHandler
from stocksense.data.loader import load_prices
from stocksense.engine.engine import Engine
from stocksense.strategies.moving_avg import MovingAverage

symbol = "RELIANCE.NS"
prices = load_prices(symbol)
close = prices["adjusted_close_price"]
average = close.rolling(200).mean()
days = list(prices.index)

engine = Engine(MovingAverage(symbol), {symbol: DataHandler.for_stock(symbol)}, 100000, start="2011-03-01")
engine.run()
slip = engine.costs.slippage_pct / 100

for trade in engine.trades[:3]:
    i = days.index(trade["date"])
    before, decided = days[i - 2], days[i - 1]
    row = prices.loc[trade["date"]]
    scaled = row["open_price"] * row["adjusted_close_price"] / row["close_price"]
    expected = scaled * (1 + slip if trade["side"] == "buy" else 1 - slip)

    print(trade["side"], trade["shares"], "shares, filled on", trade["date"].date())
    print("  day before decision:", before.date(), "close", round(close[before], 2), "average", round(average[before], 2))
    print("  decision day:       ", decided.date(), "close", round(close[decided], 2), "average", round(average[decided], 2))
    print("  fill day open", round(row["open_price"], 2), "scaled", round(scaled, 2), "expected fill", round(expected, 2), "engine fill", round(trade["price"], 2))