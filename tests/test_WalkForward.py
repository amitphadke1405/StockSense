import pandas as pd

import pytest

from stocksense.engine.costs import Costs
from stocksense.strategies.buy_and_hold import BuyAndHold
from stocksense.validation.walk_forward import make_windows, walk_forward

d = pd.Timestamp
days = list(pd.bdate_range("2024-01-01", periods=10))


def test_windows():
    windows = make_windows(days, train_days=4, test_days=2, step_days=2)
    assert windows == [
        (d("2024-01-01"), d("2024-01-04"), d("2024-01-05"), d("2024-01-08")),
        (d("2024-01-03"), d("2024-01-08"), d("2024-01-09"), d("2024-01-10")),
        (d("2024-01-05"), d("2024-01-10"), d("2024-01-11"), d("2024-01-12")),
    ]


def test_too_little_data():
    assert make_windows(days, train_days=8, test_days=3, step_days=1) == []


def test_train_always_before_test():
    many = list(pd.bdate_range("2011-01-03", periods=3000))
    windows = make_windows(many)
    assert len(windows) == 6
    for train_start, train_end, test_start, test_end in windows:
        assert train_start < train_end < test_start < test_end


def test_test_windows_join_up():
    many = list(pd.bdate_range("2011-01-03", periods=3000))
    windows = make_windows(many)
    for before, after in zip(windows, windows[1:]):
        assert many.index(before[3]) + 1 == many.index(after[2])

class Cash:
    def decide(self, handlers, portfolio):
        return None


def fake_prices(closes):
    days = pd.bdate_range("2024-01-01", periods=len(closes))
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


closes = [10, 10, 12, 14, 16, 20, 15, 10, 5, 5, 10, 20]
candidates = {
    "Buy and hold": lambda: BuyAndHold("AAA.NS"),
    "Cash": lambda: Cash(),
}


def run_walk():
    return walk_forward(fake_prices(closes), "AAA.NS", candidates, costs=Costs.none(),
                        train_days=6, test_days=3, step_days=3)


def test_picks_use_only_the_past():
    table, equity, benchmark = run_walk()
    assert list(table["chosen"]) == ["Buy and hold", "Cash"]


def test_stitched_equity():
    table, equity, benchmark = run_walk()
    assert equity.tolist() == pytest.approx([75000, 50000, 25000, 25000, 25000, 25000])
    assert equity.index.is_monotonic_increasing and equity.index.is_unique


def test_returns_per_window():
    table, equity, benchmark = run_walk()
    assert table["test_return"].tolist() == pytest.approx([-0.75, 0.0])
    assert table["hold_return"].tolist() == pytest.approx([-0.75, 3.0])


def test_benchmark_runs_the_whole_test_span():
    table, equity, benchmark = run_walk()
    assert benchmark.tolist() == pytest.approx([75000, 50000, 25000, 25000, 50000, 100000])