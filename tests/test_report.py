import pandas as pd

from stocksense.data.data_handler import DataHandler
from stocksense.engine.costs import Costs
from stocksense.engine.engine import Engine
from stocksense.reports.html_report import line_chart, make_report, rupees
from stocksense.strategies.buy_and_hold import BuyAndHold


def fake_prices(closes):
    days = pd.date_range("2024-01-01", periods=len(closes), freq="B")
    return pd.DataFrame(
        {
            "open_price": closes,
            "high_price": closes,
            "low_price": closes,
            "close_price": closes,
            "adjusted_close_price": closes,
            "volume": 1000,
        },
        index=days,
    )


def test_rupees():
    assert rupees(999) == "₹999"
    assert rupees(100000) == "₹1,00,000"
    assert rupees(673540) == "₹6,73,540"
    assert rupees(12345678) == "₹1,23,45,678"


def test_flat_chart():
    flat = pd.Series([5, 5, 5], index=pd.date_range("2024-01-01", periods=3))
    assert "<polyline" in line_chart({"a": flat}, rupees)


def test_report_file(tmp_path):
    handlers = {"AAA.NS": DataHandler(fake_prices([100, 110, 99, 120, 150]))}
    engine = Engine(BuyAndHold("AAA.NS"), handlers, 100000, costs=Costs.none())
    table = engine.run()
    path = tmp_path / "report.html"
    make_report([("Buy and hold", engine, table)], "Test report", path)
    page = path.read_text(encoding="utf-8")
    assert "Test report" in page
    assert "Buy and hold" in page
    assert "₹1,36,360" in page
    assert page.count("<svg") == 2