import pandas as pd
import pytest

from stocksense.data.data_handler import DataHandler, FutureDataError


def make_fake_prices(closing_prices: list[float]) -> pd.DataFrame:
    """A tiny price table where open, high, low and close are all the same."""
    business_days = pd.date_range("2024-01-01", periods=len(closing_prices), freq="B")
    return pd.DataFrame(
        {
            "open_price": closing_prices,
            "high_price": closing_prices,
            "low_price": closing_prices,
            "close_price": closing_prices,
            "adjusted_close_price": closing_prices,
            "volume": 1000,
        },
        index=business_days,
    )


def make_handler_with_ten_days() -> DataHandler:
    # Closing prices are 100, 101, 102 ... 109
    return DataHandler(make_fake_prices([100 + day for day in range(10)]))


def test_asking_for_a_future_date_raises_an_error():
    handler = make_handler_with_ten_days()
    days = handler.trading_days()
    handler.set_today(days[3])
    with pytest.raises(FutureDataError):
        handler.get_prices_on(days[4])


def test_last_n_days_never_includes_future_rows():
    handler = make_handler_with_ten_days()
    days = handler.trading_days()
    handler.set_today(days[3])
    recent_days = handler.last_n_days(100)  # ask for far more than exists
    assert recent_days.index.max() == days[3]
    assert len(recent_days) == 4


def test_latest_prices_are_todays_prices():
    handler = make_handler_with_ten_days()
    days = handler.trading_days()
    handler.set_today(days[5])
    assert handler.latest_prices()["close_price"] == 105


def test_time_cannot_go_backwards():
    handler = make_handler_with_ten_days()
    days = handler.trading_days()
    handler.set_today(days[5])
    with pytest.raises(ValueError):
        handler.set_today(days[2])


def test_reading_before_setting_today_raises_an_error():
    handler = make_handler_with_ten_days()
    with pytest.raises(ValueError):
        handler.latest_prices()


def test_editing_returned_data_does_not_change_the_handler():
    handler = make_handler_with_ten_days()
    days = handler.trading_days()
    handler.set_today(days[5])
    recent_days = handler.last_n_days(3)
    recent_days["close_price"] = 0  # a careless strategy messing with the data
    assert handler.last_n_days(3)["close_price"].min() > 0