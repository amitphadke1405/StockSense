import sys

import pandas as pd

from stocksense.data.loader import load_prices
from stocksense.metrics.metrics import cagr, max_drawdown
from stocksense.validation.candidates import candidates
from stocksense.validation.walk_forward import walk_forward

symbol = sys.argv[1] if len(sys.argv) > 1 else "RELIANCE.NS"
prices = load_prices(symbol)
table, equity, benchmark = walk_forward(prices, symbol, candidates(symbol))

pd.options.display.float_format = "{:,.2f}".format
print(table.to_string(index=False))
print()
print("walk-forward  final", round(equity.iloc[-1]), f"cagr {cagr(equity):.1%}", f"worst fall {max_drawdown(equity):.1%}")
print("buy and hold  final", round(benchmark.iloc[-1]), f"cagr {cagr(benchmark):.1%}", f"worst fall {max_drawdown(benchmark):.1%}")