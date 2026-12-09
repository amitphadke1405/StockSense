import sys

from stocksense.data.loader import load_prices
from stocksense.validation.showcase import run_overfitting_showcase

symbol = sys.argv[1] if len(sys.argv) > 1 else "RELIANCE.NS"
n_strategies = int(sys.argv[2]) if len(sys.argv) > 2 else 200

# Use the most recent ~3 years (756 trading days) so 200 full Engine runs stay fast
prices = load_prices(symbol).iloc[-756:]
result = run_overfitting_showcase(
    prices,
    symbol,
    n_strategies=n_strategies,
    n_slices=8,
    registry_path="output/showcase_trials.csv",
)

ci = result["bootstrap_ci"]
print(f"=== Overfitting Showcase: {result['n_strategies']} random strategies on {result['symbol']} ===")
print(f"Lucky winner        : {result['winner']}")
print(f"Winner Sharpe       : {result['winner_sharpe']:.2f}")
print(f"Winner CAGR         : {result['winner_cagr']:.1%}")
print(f"Winner Max Drawdown : {result['winner_max_drawdown']:.1%}")
print(f"Naive PSR (N=1)     : {result['psr']:.1%}")
print(f"Expected Max Sharpe : {result['expected_max_sharpe']:.2f} (from {result['n_strategies']} random trials)")
print(f"Deflated Sharpe DSR : {result['dsr']:.1%}")
print(f"95% Block Boot CI   : [{ci['low']:.2f}, {ci['high']:.2f}]")
print(f"PBO (CSCV)          : {result['pbo']:.1%} (OOS loss prob: {result['prob_oos_loss']:.1%})")
print(
    f"IS vs OOS Sharpe    : {result['mean_is_winner_sharpe']:.2f} in-sample -> "
    f"{result['mean_oos_winner_sharpe']:.2f} out-of-sample"
)
print(f"Verdict             : {'FLAGGED AS LIKELY LUCK' if result['flagged_as_luck'] else 'Passed'}")
