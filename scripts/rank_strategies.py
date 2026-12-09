import sys

import pandas as pd

from stocksense.data.loader import load_prices
from stocksense.product.ranking import rank_strategies

symbol = sys.argv[1] if len(sys.argv) > 1 else "RELIANCE.NS"
prices = load_prices(symbol)
result = rank_strategies(prices, symbol)

table = result["table"]
display = pd.DataFrame(
    {
        "Strategy": table["strategy"],
        "OOS Sharpe": table["oos_sharpe"].map(lambda v: "n/a" if pd.isna(v) else f"{v:.2f}"),
        "OOS CAGR": table["oos_cagr"].map(lambda v: f"{v:.1%}"),
        "OOS MaxDD": table["oos_max_drawdown"].map(lambda v: f"{v:.1%}"),
        "IS Sharpe": table["is_sharpe"].map(lambda v: "n/a" if pd.isna(v) else f"{v:.2f}"),
        "DSR": table["dsr"].map(lambda v: "n/a" if pd.isna(v) else f"{v:.0%}"),
        "95% CI": [
            "n/a" if pd.isna(low) else f"[{low:.2f}, {high:.2f}]"
            for low, high in zip(table["ci_low"], table["ci_high"])
        ],
        "Trades": table["total_trades"],
        "Verdict": table["verdict"],
    }
)

print(
    f"=== Strategy Ranking for {result['symbol']} "
    f"(recent period: {result['oos_start'].date()} to {result['oos_end'].date()}) ==="
)
print(f"Trials counted: {result['n_trials']} | PBO across candidates: {result['pbo']:.1%}\n")
print(display.to_string(index=False))
print()
for name, text in zip(table["strategy"], table["warnings"]):
    print(f"{name}: {text}")
if result["pbo"] >= 0.5:
    print("\nHigh PBO: the best-looking candidate on past data often does worse afterwards.")