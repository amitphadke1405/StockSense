import pytest

from stocksense.data.loader import COLUMN_NAME_MAP, load_prices


def test_loaded_prices_have_our_standard_columns():
    prices = load_prices("RELIANCE.NS")
    assert list(prices.columns) == list(COLUMN_NAME_MAP.values())


def test_dates_are_in_increasing_order():
    prices = load_prices("RELIANCE.NS")
    assert prices.index.is_monotonic_increasing


def test_missing_stock_gives_a_clear_error():
    with pytest.raises(FileNotFoundError):
        load_prices("NOT_A_REAL_STOCK.NS")