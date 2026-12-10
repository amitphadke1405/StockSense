from stocksense.product.today import action


def test_buy_and_sell():
    assert action({"ABC": 1.0}, False, "ABC") == "Buy"
    assert action({}, True, "ABC") == "Sell"


def test_no_change():
    assert action(None, True, "ABC") == "Hold"
    assert action(None, False, "ABC") == "Stay out"