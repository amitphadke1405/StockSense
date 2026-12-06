# Momentum: hold the stock if it has been rising over the past year, else stay in cash.
# We compare the price "skip" days ago with the price "lookback" days ago.
# Skipping the last month is the convention used, because very recent moves often bounce back.
# With skip=0 this is the plain 52 week return.
class Momentum:
    def __init__(self, symbol, lookback=252, skip=21):
        self.symbol = symbol
        self.lookback = lookback
        self.skip = skip

    # The engine calls this every day.
    # Return targets like {"RELIANCE.NS": 1.0}, or None to change nothing.
    def decide(self, handlers, portfolio):
        recent = handlers[self.symbol].last_n_days(self.lookback + 1)["adjusted_close_price"]
        # not enough history yet
        if len(recent) < self.lookback + 1:
            return None

        past = recent.iloc[0]
        latest = recent.iloc[-1 - self.skip]
        rising = latest > past
        holding = portfolio.shares_of(self.symbol) > 0

        if rising and not holding:
            return {self.symbol: 1.0}  # buy with everything
        if not rising and holding:
            return {self.symbol: 0.0}  # sell it all
        return None