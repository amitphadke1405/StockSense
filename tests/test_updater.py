import pandas as pd
from stocksense.data import updater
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

#saves two days, then pretends Yahoo sends three
def fake_update(last_close, tmp_path, monkeypatch):
    old = make_rows(12.5).iloc[:2]
    old.index.name = "date"
    path = tmp_path / "AAA_NS.parquet"
    old.to_parquet(path)

    class FakeTicker:
        def __init__(self, symbol):
            pass

        def history(self, **kwargs):
            rows = make_rows(last_close)
            rows.index = rows.index.tz_localize("Asia/Kolkata")
            return rows

    monkeypatch.setattr(updater, "RAW_DIR", tmp_path)
    monkeypatch.setattr(updater, "last_done_day", lambda: pd.Timestamp("2026-12-07"))
    monkeypatch.setattr(updater.yf, "Ticker", FakeTicker)

    message = updater.update_one("AAA.NS")
    return message, pd.read_parquet(path)


def test_adds_new_day(tmp_path, monkeypatch):
    message, saved = fake_update(12.5, tmp_path, monkeypatch)
    assert message == "added 1 new days"
    assert len(saved) == 3


def test_blank_day_not_saved(tmp_path, monkeypatch):
    message, saved = fake_update(None, tmp_path, monkeypatch)
    assert message == "no new trading days"
    assert len(saved) == 2


def test_big_jump_not_saved(tmp_path, monkeypatch):
    message, saved = fake_update(30.0, tmp_path, monkeypatch)
    assert message.startswith("SKIPPED")
    assert len(saved) == 2