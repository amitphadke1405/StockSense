# Mean reversion: buy when the price falls unusually far below its recent average,
# sell when it climbs back up to the average.
# "Unusually far" is counted in standard deviations, which is how much the price normally changes.
class MeanReversion:
    def __init__(self, symbol, days=20, drop=2.0):
        self.symbol = symbol
        self.days = days
        self.drop = drop  # how many standard deviations below the average counts as a dip

    # The engine calls this every day.
    # Return targets like {"RELIANCE.NS": 1.0}, or None to change nothing.
    def decide(self, handlers, portfolio):
        recent = handlers[self.symbol].last_n_days(self.days)["adjusted_close_price"]
        # not enough history yet
        if len(recent) < self.days:
            return None

        price = recent.iloc[-1]
        average = recent.mean()
        spread = recent.std()
        
        if spread == 0:
            return None

        score = (price - average) / spread
        holding = portfolio.shares_of(self.symbol) > 0

        if score < -self.drop and not holding:
            return {self.symbol: 1.0}  # buy the dip with everything
        if price >= average and holding:
            return {self.symbol: 0.0}  # recovered, sell it all
        return None