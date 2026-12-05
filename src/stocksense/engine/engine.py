import pandas as pd

from stocksense.engine.portfolio import Portfolio

# Trades smaller than this are just computer rounding noise, so we skip them
TINY = 0.000000001


# Replays history day by day. Each day it asks the strategy what it wants,
# makes the trades, and records how much the account is worth.
class Engine:
    def __init__(self, strategy, handlers, cash, start=None, end=None):
        self.strategy = strategy
        self.handlers = handlers  # symbol- DataHandler, like {"RELIANCE.NS": handler}
        self.cash = cash
        self.start = start
        self.end = end

    # Returns a table with one row per day and three columns:
    # cash, holdings and total
    def run(self):
        portfolio = Portfolio(self.cash)
        rows = {}

        for day in self.get_days():
            # move "today" forward for every stock
            for handler in self.handlers.values():
                handler.set_today(day)
            prices = self.get_prices()

            # ask the strategy what it wants, then trade
            targets = self.strategy.decide(self.handlers, portfolio)
            if targets is not None:
                self.trade(targets, portfolio, prices)

            # record how the account looks at the end of the day
            holdings = sum(portfolio.shares_of(s) * p for s, p in prices.items())
            rows[day] = {
                "cash": portfolio.cash,
                "holdings": holdings,
                "total": portfolio.total_value(prices),
            }

        return pd.DataFrame.from_dict(rows, orient="index").rename_axis("date")

    # Days we replay: days when every stock traded, inside the start and end dates
    def get_days(self):
        day_sets = [set(h.trading_days()) for h in self.handlers.values()]
        days = sorted(set.intersection(*day_sets))
        if self.start is not None:
            days = [d for d in days if d >= pd.Timestamp(self.start)]
        if self.end is not None:
            days = [d for d in days if d <= pd.Timestamp(self.end)]
        if not days:
            raise ValueError("No trading days to replay")
        return days

    def get_prices(self):
        return {
            symbol: handler.latest_prices()["adjusted_close_price"]
            for symbol, handler in self.handlers.items()
        }

    # Buy and sell so our holdings match the strategy's target percentages
    def trade(self, targets, portfolio, prices):
        if sum(targets.values()) > 1.000001:
            raise ValueError("Targets add up to more than 100%")
        for symbol in targets:
            if symbol not in prices:
                raise ValueError(f"Strategy asked for {symbol}, but it was not loaded")

        total = portfolio.total_value(prices)

        # a stock we hold but the strategy did not mention gets a target of zero
        changes = {}
        for symbol in set(targets) | set(portfolio.shares_owned):
            wanted = targets.get(symbol, 0.0) * total / prices[symbol]
            changes[symbol] = wanted - portfolio.shares_of(symbol)

        # sell first, so the cash is there before we buy
        for symbol, change in changes.items():
            if change < -TINY:
                portfolio.sell(symbol, -change, prices[symbol])
        for symbol, change in changes.items():
            if change > TINY:
                portfolio.buy(symbol, change, prices[symbol])