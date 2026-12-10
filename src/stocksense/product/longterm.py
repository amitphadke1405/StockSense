import pandas as pd


def last_years(close, years):
    return close[close.index >= close.index[-1] - pd.DateOffset(years=years)]


def buy(money, price, costs, whole=True):
    fill = costs.fill_price(price, True)
    if not whole:
        return (money - costs.charges(money, True)) / fill, 0.0

    shares = int(money // fill)
    while shares > 0 and shares * fill + costs.charges(shares * fill, True) > money:
        shares -= 1
    if shares == 0:
        return 0, money
    return shares, money - shares * fill - costs.charges(shares * fill, True)


def as_table(data):
    if isinstance(data, pd.Series):
        return pd.DataFrame({"price": data, "split": 0.0, "dividend": 0.0})
    return data


def invest(data, payments, costs, whole=True):
    data = as_table(data)
    buy_days = set(data.groupby([data.index.year, data.index.month]).head(1).index)
    shares, cash, new_money = 0, 0.0, False
    values = []
    for row in data.itertuples():
        day = row.Index
        if row.split > 0:
            total = shares * row.split
            shares = int(total + 1e-9) if whole else total
            cash += (total - shares) * row.price
        if shares and row.dividend > 0:
            cash += shares * row.dividend
            new_money = True
        if day in payments.index:
            cash += payments[day]
            new_money = True
        if day in buy_days and new_money:
            bought, cash = buy(cash, row.price, costs, whole)
            shares += bought
            new_money = False
        values.append(shares * row.price + cash)
    return pd.Series(values, index=data.index)


def sip(data, monthly, costs, whole=True):
    days = data.groupby([data.index.year, data.index.month]).head(1).index
    payments = pd.Series(float(monthly), index=days)
    paid = payments.reindex(data.index, fill_value=0).cumsum()
    return invest(data, payments, costs, whole), paid


def lump_sum(data, money, costs, whole=True):
    payments = pd.Series(float(money), index=data.index[:1])
    return invest(data, payments, costs, whole)


def xirr(payments, end_day, end_value):
    # find the yearly rate that grows every payment into the final value
    low, high = -0.99, 10.0
    for _ in range(100):
        rate = (low + high) / 2
        grown = sum(
            money * (1 + rate) ** ((end_day - day).days / 365.25)
            for day, money in payments
        )
        if grown > end_value:
            high = rate
        else:
            low = rate
    return rate


def rolling(close, years):
    ends = close[close.index >= close.index[0] + pd.DateOffset(years=years)]
    if ends.empty:
        return ends
    starts = close.asof(ends.index - pd.DateOffset(years=years))
    return pd.Series((ends.values / starts.values) ** (1 / years) - 1, index=ends.index)


def worst_fall(close):
    down = close / close.cummax() - 1
    bottom = down.idxmin()
    peak = close[:bottom].idxmax()
    after = close[bottom:]
    back = after[after >= close[peak]]
    return {
        "fall": down.min(),
        "peak": peak,
        "bottom": bottom,
        "back": None if back.empty else back.index[0],
    }


def basket(stocks, money, costs):
    share = money / len(stocks.keys())
    values = [lump_sum(stocks[name], share, costs) for name in stocks.keys()]
    return pd.concat(values, axis=1).ffill().dropna().sum(axis=1)


