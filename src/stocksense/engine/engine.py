import pandas as pd

from stocksense.engine.costs import Costs
from stocksense.engine.portfolio import Portfolio, PortfolioView
from stocksense.data.data_handler import HandlerView

# Replays history day by day. The strategy decides after seeing today's close,
# and the trade happens at tomorrow's open, like in real life.
class Engine:
    def __init__(self, strategy, handlers, cash, start=None, end=None, costs=None):
        self.strategy = strategy
        self.handlers = handlers  # symbol- DataHandler, like {"RELIANCE.NS": handler}
        self.views = {symbol: HandlerView(h) for symbol, h in handlers.items()}
        self.cash = cash
        self.start = start
        self.end = end
        # if no costs are given we use the realistic default settings
        self.costs = costs if costs is not None else Costs()
        # filled in by run(), so reports can show how much was lost to costs
        self.charges_paid = 0.0
        self.trades_made = 0
        self.traded_value = 0.0  # total rupees bought and sold
        self.trades = []
        self.today = None

    # Returns a table with one row per day and three columns:
    # cash, holdings and total
    def run(self):
        portfolio = Portfolio(self.cash)
        view = PortfolioView(portfolio)
        self.charges_paid = 0.0
        self.trades_made = 0
        self.traded_value = 0.0
        self.trades = []
        rows = {}
        orders = None  # what the strategy wanted yesterday, waiting for today's open

        for day in self.get_days():
            self.today = day
            # move "today" forward for every stock
            for handler in self.handlers.values():
                handler.set_today(day)
            prices = self.get_prices()

            # yesterday's decision gets traded at today's open
            if orders is not None:
                self.trade(orders, portfolio, self.get_open_prices())

            # today's decision uses data up to today's close, and waits for tomorrow
            orders = self.strategy.decide(self.views, view)
            if orders is not None:
                self.check_targets(orders, prices)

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

    # Today's opening price for each stock, scaled the same way as the adjusted close
    # (open x adjusted close / close), so old prices stay comparable
    def get_open_prices(self):
        opens = {}
        for symbol, handler in self.handlers.items():
            row = handler.latest_prices()
            opens[symbol] = row["open_price"] * row["adjusted_close_price"] / row["close_price"]
        return opens

    # Catch bad targets on the day the strategy asks, not a day later
    def check_targets(self, targets, prices):
        if sum(targets.values()) > 1.000001:
            raise ValueError("Targets add up to more than 100%")
        for symbol in targets:
            if symbol not in prices:
                raise ValueError(f"Strategy asked for {symbol}, but it was not loaded")

    # Buy and sell whole shares so our holdings get close to the target percentages
    def trade(self, targets, portfolio, opens):
        total = portfolio.total_value(opens)
        symbols = sorted(set(targets) | set(portfolio.shares_owned))

        # sell first, so the cash is there before we buy
        for symbol in symbols:
            want_value = targets.get(symbol, 0.0) * total
            want_shares = int(want_value / opens[symbol])
            too_many = portfolio.shares_of(symbol) - want_shares
            if too_many > 0:
                self.do_sell(symbol, too_many, opens[symbol], portfolio)

        for symbol in symbols:
            want_value = targets.get(symbol, 0.0) * total
            missing = want_value - portfolio.shares_of(symbol) * opens[symbol]
            budget = min(missing, portfolio.cash)
            if budget > 0:
                self.do_buy(symbol, budget, opens[symbol], portfolio)

    def log_trade(self, symbol, side, shares, price, charges):
        self.trades.append({
            "date": self.today,
            "symbol": symbol,
            "side": side,
            "shares": shares,
            "price": price,
            "charges": charges,
        })

    def do_sell(self, symbol, shares, open_price, portfolio):
        price = self.costs.fill_price(open_price, False)
        charges = self.costs.charges(shares * price, False)
        portfolio.sell(symbol, shares, price, charges)
        self.charges_paid += charges
        self.trades_made += 1
        self.traded_value += shares * price
        self.log_trade(symbol, "sell", shares, price, charges)

    def do_buy(self, symbol, budget, open_price, portfolio):
        price = self.costs.fill_price(open_price, True)
        # guess how many shares fit once the charges are paid too
        charge_rate = self.costs.charges(budget, True) / budget
        shares = int(budget / (price * (1 + charge_rate)))
        # the guess can be one share too many, so step down until we can afford it
        while shares > 0:
            charges = self.costs.charges(shares * price, True)
            if shares * price + charges <= portfolio.cash:
                break
            shares -= 1
        if shares <= 0:
            return
        portfolio.buy(symbol, shares, price, charges)
        self.charges_paid += charges
        self.trades_made += 1
        self.traded_value += shares * price
        self.log_trade(symbol, "buy", shares, price, charges)