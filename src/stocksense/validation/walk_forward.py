import pandas as pd

from stocksense.data.data_handler import DataHandler
from stocksense.engine.engine import Engine
from stocksense.metrics.metrics import sharpe
from stocksense.strategies.buy_and_hold import BuyAndHold


def make_windows(days, train_days=1260, test_days=252, step_days=252):
    windows = []
    start = 0
    while start + train_days + test_days <= len(days):
        train_end = start + train_days
        test_end = train_end + test_days
        windows.append((days[start], days[train_end - 1], days[train_end], days[test_end - 1]))
        start += step_days
    return windows


def run_one(prices, symbol, strategy, cash, start, end, costs=None):
    engine = Engine(strategy, {symbol: DataHandler(prices)}, cash, start=start, end=end, costs=costs)
    return engine.run()["total"]


def score(total):
    value = sharpe(total)
    return 0.0 if pd.isna(value) else value


def pick_best(prices, symbol, candidates, start, end, costs):
    scores = {}
    for name, make in candidates.items():
        scores[name] = score(run_one(prices, symbol, make(), 100000, start, end, costs))
    best = max(scores, key=scores.get)
    return best, scores[best]


def growth_over_test(prices, symbol, make, window, costs):
    train_start, train_end, test_start, test_end = window
    total = run_one(prices, symbol, make(), 100000, train_start, test_end, costs)
    return total.loc[test_start:] / total.loc[train_end]


def walk_forward(prices, symbol, candidates, cash=100000, costs=None, **sizes):
    windows = make_windows(list(prices.index), **sizes)
    if not windows:
        raise ValueError("Not enough data for even one window")

    def hold():
        return BuyAndHold(symbol)

    start_cash = cash
    rows = []
    pieces = []
    for window in windows:
        train_start, train_end, test_start, test_end = window
        best, train_score = pick_best(prices, symbol, candidates, train_start, train_end, costs)
        growth = growth_over_test(prices, symbol, candidates[best], window, costs)
        held = growth_over_test(prices, symbol, hold, window, costs)
        rows.append({
            "train_start": train_start,
            "test_start": test_start,
            "test_end": test_end,
            "chosen": best,
            "train_sharpe": train_score,
            "test_return": growth.iloc[-1] - 1,
            "hold_return": held.iloc[-1] - 1,
        })
        pieces.append(cash * growth)
        cash = cash * growth.iloc[-1]

    whole = (windows[0][0], windows[0][1], windows[0][2], windows[-1][3])
    benchmark = start_cash * growth_over_test(prices, symbol, hold, whole, costs)
    return pd.DataFrame(rows), pd.concat(pieces), benchmark