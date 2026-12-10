from pathlib import Path

import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest

from stocksense.data import loader, updater

DASHBOARD_PATH = str(Path(__file__).resolve().parents[1] / "app" / "dashboard.py")


def _write_fake_universe(tmp_path):
    rng = np.random.default_rng(3)
    closes = 100.0 * np.cumprod(1.0 + rng.normal(0.0005, 0.015, size=320))
    days = pd.bdate_range("2023-01-02", periods=320)
    raw = pd.DataFrame(
        {
            "Open": closes,
            "High": closes * 1.01,
            "Low": closes * 0.99,
            "Close": closes,
            "Adj Close": closes,
            "Volume": 10000,
        },
        index=days,
    )
    raw.to_parquet(tmp_path / "AAA_NS.parquet")
    (tmp_path / "NSEI.parquet").write_bytes((tmp_path / "AAA_NS.parquet").read_bytes())
    universe = tmp_path / "universe.txt"
    universe.write_text("AAA\n", encoding="utf-8")
    return universe


def test_dashboard_buy_and_hold_momentum_and_ranking(tmp_path, monkeypatch):
    universe = _write_fake_universe(tmp_path)
    monkeypatch.setattr(loader, "RAW_DATA_FOLDER", tmp_path)
    monkeypatch.setattr(updater, "UNIVERSE_FILE", universe)
    monkeypatch.chdir(tmp_path)

    at = AppTest.from_file(DASHBOARD_PATH, default_timeout=30)
    at.session_state["page"] = "trade"
    at.run()
    assert not at.exception

    # Default strategy is "Buy and hold"; clicking Run must not raise duplicate-column errors
    run_btn = next(btn for btn in at.button if btn.label == "Run")
    run_btn.click().run()
    assert not at.exception
    assert len(at.dataframe) >= 1

    # Switch to Momentum and shrink lookback below 21 to verify skip clamping
    strat_box = next(sb for sb in at.selectbox if sb.label == "Strategy")
    strat_box.select("Momentum").run()
    assert not at.exception

    lookback_input = next(ni for ni in at.number_input if ni.label == "Lookback days")
    lookback_input.set_value(20).run()
    assert not at.exception

    run_btn = next(btn for btn in at.button if btn.label == "Run")
    run_btn.click().run()
    assert not at.exception

    rank_btn = next(btn for btn in at.button if btn.label == "Run ranking")
    rank_btn.click().run()
    assert not at.exception
