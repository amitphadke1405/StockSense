# Assumptions and limitations

StockSense tests trading strategies and long-term investment plans on old stock prices. It only tells what would have happened in the past, so please don't treat it as investment advice.

## About the data

- I took daily prices from Yahoo Finance (using yfinance).
- I picked companies that are well known in current stock market.
- Nifty 50 data does not include dividends but the stock data does. So the stock gets a small advantage in the comparison.
- If Yahoo gives a blank price for some day, the app skips it, and that day may stay missing.

## About trading and charges

- The strategy decides after the market closes, and the trade happens at the next day's opening price.
- Strategy tests include STT, stamp duty, exchange charges, SEBI fee and GST, using current rates for all past years.
- Capital gains tax is not included, so the real profit will be lower.
- Money kept as cash earns no interest in this project's considerations.

## About the results

- If you try many strategies, one of them may look good just by luck. I have added checks for this.
- Something that worked before may not work again.