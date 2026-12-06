from stocksense.data.data_handler import DataHandler
from stocksense.data.loader import load_prices
from stocksense.engine.engine import Engine
from stocksense.strategies.buy_and_hold import BuyAndHold

SYMBOL = "RELIANCE.NS"
CASH = 100000

handler = DataHandler.for_stock(SYMBOL)
engine = Engine(BuyAndHold(SYMBOL), {SYMBOL: handler}, CASH)
result = engine.run()

final = result["total"].iloc[-1]
print(f"{SYMBOL}: {result.index[0].date()} to {result.index[-1].date()}")
print(f"Started with {CASH:,.0f}, ended with {final:,.0f}")
print(f"Total return: {final / CASH - 1:.0%}")
print(f"Lowest value along the way: {result['total'].min():,.0f}")

# check by hand- money should grow exactly like the price did
prices = load_prices(SYMBOL)["adjusted_close_price"]
print(f"Hand check: {CASH * prices.iloc[-1] / prices.iloc[0]:,.0f}")