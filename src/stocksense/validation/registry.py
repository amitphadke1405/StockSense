import csv
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from stocksense.metrics.metrics import cagr, max_drawdown, sharpe

FIELDS = [
    "time", "tag", "symbol", "strategy", "params", "start", "end", "days",
    "sharpe", "cagr", "max_drawdown", "skew", "excess_kurtosis",
    "final_value", "trades", "costs_paid",
]


class TrialRegistry:
    def __init__(self, path="output/trials.csv"):
        self.path = Path(path)

    def record(self, tag, symbol, strategy, engine, table, params=None):
        total = table["total"]
        returns = total.pct_change().dropna()
        row = {
            "time": datetime.now().isoformat(timespec="seconds"),
            "tag": tag,
            "symbol": symbol,
            "strategy": strategy,
            "params": json.dumps(params or {}, sort_keys=True),
            "start": total.index[0].date(),
            "end": total.index[-1].date(),
            "days": len(total),
            "sharpe": sharpe(total),
            "cagr": cagr(total),
            "max_drawdown": max_drawdown(total),
            "skew": returns.skew(),
            "excess_kurtosis": returns.kurt(),
            "final_value": total.iloc[-1],
            "trades": engine.trades_made,
            "costs_paid": engine.charges_paid,
        }
        self.path.parent.mkdir(parents=True, exist_ok=True)
        is_new = not self.path.exists()
        with open(self.path, "a", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            if is_new:
                writer.writeheader()
            writer.writerow(row)

    def read(self):
        if not self.path.exists():
            return pd.DataFrame(columns=FIELDS)
        return pd.read_csv(self.path)

    def count(self, symbol=None):
        trials = self.read()
        if symbol is not None:
            trials = trials[trials["symbol"] == symbol]
        return len(trials[["symbol", "strategy", "params"]].drop_duplicates())