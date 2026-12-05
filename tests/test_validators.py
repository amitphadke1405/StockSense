import pandas as pd

from stocksense.data.validators import (
    check_for_big_price_jumps,
    check_for_duplicate_dates,
    check_for_long_gaps,
    find_all_problems,
)


def make_fake_prices(closing_prices: list[float]) -> pd.DataFrame:
    """A  price table where open, high, low and close are all the same."""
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


def test_clean_data_has_no_problems():
    prices = make_fake_prices([100, 101, 102, 103, 104, 105])
    assert find_all_problems(prices) == []


def test_duplicate_date_is_found():
    prices = make_fake_prices([100, 101, 102, 103])
    prices_with_repeat = pd.concat([prices, prices.iloc[[0]]])
    assert len(check_for_duplicate_dates(prices_with_repeat)) == 1


def test_fifty_percent_jump_is_found():
    prices = make_fake_prices([100, 101, 102, 153, 154])
    assert len(check_for_big_price_jumps(prices)) == 1


def test_long_gap_is_found():
    prices = make_fake_prices([100 + day for day in range(12)])
    prices_with_hole = prices.drop(prices.index[3:8])  # remove 5 trading days
    assert len(check_for_long_gaps(prices_with_hole)) == 1