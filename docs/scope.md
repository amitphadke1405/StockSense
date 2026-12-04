# StockSense: Scope

## One-line purpose
Test a trading strategy on real stock history and tell the user, honestly,
whether the result looks like skill or luck.

## What it WILL do (v1)
- Equities only (liquid stocks plus one market index), **daily bars** only
- Run strategies bar by bar with no access to future data
- Realistic fills: a signal on day t executes at day t+1 open
- Commission and slippage on by default
- Metrics: CAGR, volatility, Sharpe, max drawdown, turnover
- Honest validation: walk-forward testing, a log of every run,
  Deflated Sharpe Ratio, bootstrap confidence intervals, overfitting probability
- Built-in example strategies: buy-and-hold, moving average, momentum, mean reversion
- Strategy ranking for a chosen stock, with luck warnings
- "Today's signal" mode, always shown next to the strategy's track record
- Paper trading with pretend money, logged daily
- Streamlit web app and HTML reports

## What it will NOT do (v1)
- No real-money trading or broker connections
- No intraday or tick data
- No options, futures, crypto or forex
- No promises or predictions of future profit
- No "buy" or "sell" advice shown without the supporting evidence
- No cloud services required to run it

## Data
- 20-50 liquid stocks plus an index, 10+ years of daily prices
- Source: yfinance, saved to local Parquet files so results stay reproducible

## Rules of the project
1. Build the smallest correct version first, then add layers.
2. Every step ends with something that runs and a test that proves it.
3. If a strategy looks amazing, assume a bug before celebrating.
4. If I fall behind, cut the Streamlit app, then paper trading, before cutting
   any testing or validation.
