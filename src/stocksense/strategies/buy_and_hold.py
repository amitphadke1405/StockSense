# Buy and hold: put all the money into one stock on day one and never sell.
# Make a fresh BuyAndHold for every backtest, because it remembers that it already bought.
class BuyAndHold:
    def __init__(self, symbol):
        self.symbol = symbol
        self.bought = False

    # The engine calls this every day.
    # Return targets like {"RELIANCE.NS": 1.0}, or None to change nothing.
    def decide(self, handlers, portfolio):
        if self.bought:
            return None
        self.bought = True
        return {self.symbol: 1.0}  # 1.0 means 100% of our money