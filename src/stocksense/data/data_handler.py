import pandas as pd

from stocksense.data.loader import load_prices


# Raised when someone asks for data from after "today"
class FutureDataError(Exception):
    pass


# Holds one stock's full price history, but only shows data up to "today".
# The backtest engine moves "today" forward one day at a time.
# Nothing after "today" can ever be read.
class DataHandler:
    def __init__(self, all_prices: pd.DataFrame):
        # private, only this class should touch it
        self._all_prices = all_prices
        self._today = None  # not set until the engine calls set_today()

    # build a DataHandler straight from a symbol like "RELIANCE.NS"
    @classmethod
    def for_stock(cls, stock_symbol: str) -> "DataHandler":
        return cls(load_prices(stock_symbol))

    # Every trading date in the data. Dates only, no prices, so it is safe to share
    def trading_days(self) -> list:
        return list(self._all_prices.index)

    # Move "today" to a new trading day. Time can only move forward
    def set_today(self, new_today) -> None:
        new_today = pd.Timestamp(new_today)
        if new_today not in self._all_prices.index:
            raise ValueError(f"{new_today.date()} is not a trading day in this data")
        if self._today is not None and new_today < self._today:
            raise ValueError("Time cannot go backwards")
        self._today = new_today

    # Today's prices (the most recent row allowed to see)
    def latest_prices(self) -> pd.Series:
        return self._prices_up_to_today().iloc[-1]

    # The most recent N days up to today. If less history exists, we return what we have
    def last_n_days(self, number_of_days: int) -> pd.DataFrame:
        return self._prices_up_to_today().tail(number_of_days)

    # Prices on one specific date. Asking for a date after today is an error
    def get_prices_on(self, date) -> pd.Series:
        date = pd.Timestamp(date)
        today = self._require_today()
        if date > today:
            raise FutureDataError(
                f"Cannot read {date.date()} because today is {today.date()}"
            )
        return self._all_prices.loc[date]

    def _prices_up_to_today(self) -> pd.DataFrame:
        today = self._require_today()
        # .copy() so nobody can change our stored data by editing what we hand out
        return self._all_prices.loc[:today].copy()

    def _require_today(self) -> pd.Timestamp:
        if self._today is None:
            raise ValueError("Call set_today() before reading any data")
        return self._today

class HandlerView:
    def __init__(self, handler: DataHandler):
        self._handler = handler

    def trading_days(self) -> list:
        today = self._handler.latest_prices().name
        return [d for d in self._handler.trading_days() if d <= today]

    def latest_prices(self) -> pd.Series:
        return self._handler.latest_prices()

    def last_n_days(self, number_of_days: int) -> pd.DataFrame:
        return self._handler.last_n_days(number_of_days)

    def get_prices_on(self, date) -> pd.Series:
        return self._handler.get_prices_on(date)