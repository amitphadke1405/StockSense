# The pretend account used inside the backtest.
# It remembers how much cash we have and how many shares of each stock we own.
class Portfolio:
    def __init__(self, starting_cash: float):
        self.cash = starting_cash
        # stock symbol -> number of shares owned, for example {"RELIANCE.NS": 12.5}
        self.shares_owned = {}

    # How many shares of this stock we own (zero if we never bought it)
    def shares_of(self, stock_symbol: str) -> float:
        return self.shares_owned.get(stock_symbol, 0.0)

    def buy(self, stock_symbol: str, number_of_shares: float, price: float, cost: float = 0.0) -> None:
        if number_of_shares <= 0 or price <= 0:
            raise ValueError("Shares and price must be positive")
        total_cost = number_of_shares * price + cost
        # tiny tolerance because computer decimals are slightly inexact
        if total_cost > self.cash + 0.000001:
            raise ValueError("Not enough cash for this purchase")
        self.cash -= total_cost
        self.shares_owned[stock_symbol] = self.shares_of(stock_symbol) + number_of_shares

    def sell(self, stock_symbol: str, number_of_shares: float, price: float, cost: float = 0.0) -> None:
        if number_of_shares <= 0 or price <= 0:
            raise ValueError("Shares and price must be positive")
        if number_of_shares > self.shares_of(stock_symbol) + 0.000001:
            raise ValueError("Cannot sell more shares than we own")
        self.cash += number_of_shares * price - cost
        self.shares_owned[stock_symbol] = self.shares_of(stock_symbol) - number_of_shares

    # Total value = cash + (shares * current price) for every stock we hold.
    # current_prices looks like {"RELIANCE.NS": 1341.6, "TCS.NS": 3200.0}
    def total_value(self, current_prices: dict) -> float:
        value = self.cash
        for stock_symbol, shares in self.shares_owned.items():
            value += shares * current_prices[stock_symbol]
        return value

class PortfolioView:
    def __init__(self, portfolio: Portfolio):
        self._portfolio = portfolio

    @property
    def cash(self) -> float:
        return self._portfolio.cash

    def shares_of(self, stock_symbol: str) -> float:
        return self._portfolio.shares_of(stock_symbol)

    def total_value(self, current_prices: dict) -> float:
        return self._portfolio.total_value(current_prices)