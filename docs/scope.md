# StockSense: Scope

## One-line purpose
Test a trading strategy on real stock history and show the user, honestly,
how much of the result could be just luck.

## What it WILL do 
- Equities only (stocks plus one market index), **daily bars** only
- Run strategies bar by bar with no access to future data
- Realistic fills:a signal on day t executes at day t+1 open
- Commission and slippage on by default
- Metrics: CAGR, volatility, Sharpe, max drawdown, turnover
- Honest validation: walk-forward testing, a log of every run,
  Deflated Sharpe Ratio, bootstrap confidence intervals, overfitting probability
- Built-in example strategies: buy-and-hold, moving average, momentum, mean reversion
- Strategy ranking for a chosen stock, with luck warnings
- "Today's signal" mode, always shown next to the strategy's track record
- Long-term investing view:SIP, lump sum and comparison with the Nifty 50
- Streamlit web app and reports

## What it will NOT do
- No real-money trading or broker connections
- No intraday or tick data
- No options, futures, crypto or forex
- No promises or predictions of future profit
- No "buy" or "sell" advice shown without the supporting evidence
- No cloud services required to run it

## Data
- A fixed list of NSE stocks plus the Nifty 50
- Daily prices from 1 January 2010 onwards (stocks listed later start from their listing)
- Source: Yahoo Finance (yfinance), saved to local Parquet files

## Rules of the project
1. Build the correct version first, then add layers if possible.
2. Every step ends with something that runs and a test that proves it.
