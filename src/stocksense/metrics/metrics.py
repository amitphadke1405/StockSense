# metrics.py - numbers that describe how a strategy did, from the daily account value
# "total" is the Engine's total column: one account value per day, dates as the index

TRADING_DAYS = 252


# how many years the series covers
def years_of(total):
    if len(total) < 2:
        raise ValueError("Need at least two days of values")
    return (total.index[-1] - total.index[0]).days / 365.25


# daily returns, like 0.01 for a 1 percent gain
def daily_returns(total):
    return total.pct_change().dropna()


# average yearly growth, with the gains compounding
def cagr(total):
    return (total.iloc[-1] / total.iloc[0]) ** (1 / years_of(total)) - 1


# how bumpy the ride was, as a yearly number
def volatility(total):
    return daily_returns(total).std() * TRADING_DAYS ** 0.5


# return per unit of bumpiness. risk_free is a yearly rate like 0.07
def sharpe(total, risk_free=0.0):
    excess = daily_returns(total) - risk_free / TRADING_DAYS
    spread = excess.std()
    if spread == 0:
        return float("nan")
    return excess.mean() / spread * TRADING_DAYS ** 0.5


# how far below the highest value so far we are, each day (0 or negative)
def drawdown(total):
    return total / total.cummax() - 1


# the worst fall from a peak, like -0.40 for 40 percent
def max_drawdown(total):
    return drawdown(total).min()


# rupees traded per year, as a multiple of the average account size
def turnover(traded_value, total):
    return traded_value / total.mean() / years_of(total)