import pytest

from stocksense.engine.portfolio import Portfolio


def test_buy():
    portfolio = Portfolio(100000)
    portfolio.buy("AAA.NS", 10, 500)  # 10 shares at 500 each costs 5000
    assert portfolio.cash == 95000
    assert portfolio.shares_of("AAA.NS") == 10


def test_value_after_price_change():
    portfolio = Portfolio(100000)
    portfolio.buy("AAA.NS", 10, 500)
    assert portfolio.total_value({"AAA.NS": 500}) == 100000  # no change right after buying
    assert portfolio.total_value({"AAA.NS": 600}) == 101000  # 10 shares gained 100 each


def test_sell():
    portfolio = Portfolio(100000)
    portfolio.buy("AAA.NS", 10, 500)
    portfolio.sell("AAA.NS", 4, 600)  # 4 shares at 600 each brings in 2400
    assert portfolio.shares_of("AAA.NS") == 6
    assert portfolio.cash == 97400


def test_cannot_spend_more_than_cash():
    portfolio = Portfolio(1000)
    with pytest.raises(ValueError):
        portfolio.buy("AAA.NS", 10, 500)


def test_cannot_sell_shares_we_do_not_own():
    portfolio = Portfolio(1000)
    with pytest.raises(ValueError):
        portfolio.sell("AAA.NS", 1, 500)


def test_two_stocks():
    portfolio = Portfolio(100000)
    portfolio.buy("AAA.NS", 10, 500)
    portfolio.buy("BBB.NS", 5, 1000)
    assert portfolio.total_value({"AAA.NS": 500, "BBB.NS": 1000}) == 100000