import pandas as pd

from stocksense.data.updater import drop_blank


def make_rows(last_close):
    days = pd.date_range("2026-12-03", periods=3, freq="B")
    return pd.DataFrame(
        {
            "Open": [10.0, 11.0, 12.0],
            "High": [11.0, 12.0, 13.0],
            "Low": [9.0, 10.0, 11.0],
            "Close": [10.5, 11.5, last_close],
            "Adj Close": [10.5, 11.5, last_close],
            "Volume": [100, 200, 300],
        },
        index=days,
    )


def test_blank_row_is_dropped():
    clean = drop_blank(make_rows(None))
    assert len(clean) == 2
    assert clean.index[-1] == pd.Timestamp("2026-12-04")


def test_complete_rows_stay():
    assert len(drop_blank(make_rows(12.5))) == 3