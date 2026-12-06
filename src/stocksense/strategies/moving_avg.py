# Moving average: hold the stock while its price is above its recent average, else stay in cash.
# The average is the mean closing price of the last "days" days.
# Price above it means the stock is trending up, price below it means trending down.
class MovingAverage:
    def __init__(self, symbol, days=200):
        self.symbol = symbol
        self.days = days

    # The engine calls this every day.
    # Return targets like {"RELIANCE.NS": 1.0}, or None to change nothing.
    def decide(self, handlers, portfolio):
        recent = handlers[self.symbol].last_n_days(self.days)["adjusted_close_price"]
        # not enough history yet to work out the average
        if len(recent) < self.days:
            return None

        price = recent.iloc[-1]
        average = recent.mean()
        holding = portfolio.shares_of(self.symbol) > 0

        if price > average and not holding:
            return {self.symbol: 1.0}  # buy with everything
        if price < average and holding:
            return {self.symbol: 0.0}  # sell it all
        return None