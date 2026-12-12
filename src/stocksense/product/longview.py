import altair as alt
import pandas as pd
import streamlit as st

from stocksense.data.loader import load_prices, load_real_prices
from stocksense.product import longterm
from stocksense.product.theme import BLUE, GREY, WHITE, finish, inr, money_chart, years_axis

NIFTY = "^NSEI"
DEFAULT_BASKET = ["RELIANCE.NS", "HDFCBANK.NS", "INFY.NS", "ITC.NS", "LT.NS"]


def show_chart(lines, styles, title=None):
    st.altair_chart(finish(money_chart(lines, styles, title), 360), width="stretch")


def returns_chart(returns):
    data = pd.DataFrame({"date": returns.index, "value": returns.values})
    chart = alt.Chart(data).mark_line(color=BLUE, strokeWidth=2).encode(
        x=years_axis(),
        y=alt.Y("value:Q", title="Return per year", axis=alt.Axis(format="%")),
        tooltip=[alt.Tooltip("date:T", format="%d %b %Y"), alt.Tooltip("value:Q", format=".1%")],
    )
    st.altair_chart(finish(chart, 260), width="stretch")


def show_longterm(symbol, prices, symbols, costs, short_name, auto_update):
    one, two, three = st.columns(3, vertical_alignment="bottom")
    monthly = one.number_input("Monthly SIP (INR)", 500, 1000000, 10000, 500)
    years = two.selectbox("Period (years)", [3, 5, 10, 15], index=2)
    window = three.selectbox("Rolling window (years)", [1, 3, 5], index=1)

    name = short_name(symbol)
    close = longterm.last_years(prices["adjusted_close_price"].dropna(), years)

    st.subheader("SIP or lump sum?")
    real = load_real_prices(symbol).loc[close.index]
    sip_value, paid = longterm.sip(real, monthly, costs, whole=symbol != NIFTY)
    total = paid.iloc[-1]
    lump_value = longterm.lump_sum(real, total, costs, whole=symbol != NIFTY)
    payments = list(paid.diff().fillna(paid.iloc[0]).loc[lambda s: s > 0].items())
    sip_rate = longterm.xirr(payments, close.index[-1], sip_value.iloc[-1])
    lump_rate = longterm.xirr([(close.index[0], total)], close.index[-1], lump_value.iloc[-1])

    one, two, three = st.columns(3)
    one.metric("Money put in", inr(total), border=True)
    two.metric("SIP value", inr(sip_value.iloc[-1]), f"{sip_rate:+.1%} XIRR", border=True)
    three.metric("Lump sum value", inr(lump_value.iloc[-1]), f"{lump_rate:+.1%} CAGR", border=True)
    show_chart(
        {"Lump sum": lump_value, "SIP": sip_value, "Money put in": paid},
        {"Lump sum": (WHITE, 2, []), "SIP": (BLUE, 2, []), "Money put in": (GREY, 1.5, [6, 4])},
    )
    st.caption(
        f"{close.index[0]:%d %b %Y} to {close.index[-1]:%d %b %Y}. "
        "The lump sum assumes you had the whole amount on the first day. Bonus and split shares are added, "
        "dividends are reinvested, and dividend tax is ignored."
    )

    st.subheader(f"Every {window} year period")
    returns = longterm.rolling(close, window)
    if returns.empty:
        st.info("Not enough history for this window.")
    else:
        one, two, three = st.columns(3)
        one.metric("Worst, per year", f"{returns.min():.1%}", border=True)
        two.metric("Middle, per year", f"{returns.median():.1%}", border=True)
        three.metric("Periods that lost money", f"{(returns < 0).mean():.0%}", border=True)
        returns_chart(returns)

    st.subheader("Worst fall and recovery")
    fall = longterm.worst_fall(close)
    if fall["back"] is None:
        recovery = "It has not recovered yet."
    else:
        months = (fall["back"] - fall["bottom"]).days / 30.4
        recovery = f"It got back to the old peak {months:.0f} months after the bottom."
    st.write(
        f"{name} fell {-fall['fall']:.1%} from {fall['peak']:%b %Y} to {fall['bottom']:%b %Y}. {recovery}"
    )

    st.subheader("Against the NIFTY 50")
    picks = st.multiselect(
        "Basket (equal money in each)",
        [s for s in symbols if s != NIFTY],
        default=[s for s in DEFAULT_BASKET if s in symbols],
        format_func=short_name,
    )
    wanted = list(dict.fromkeys([NIFTY, symbol] + picks))
    columns = {}
    for item in wanted:
        try:
            auto_update(item)
        except Exception:
            st.warning(f"Could not update {short_name(item)}, using saved prices.")
        columns[item] = load_prices(item)["adjusted_close_price"]
    table = longterm.last_years(pd.DataFrame(columns).dropna(), years)

    real = {
        item: load_real_prices(item).dropna(subset=["price"]).loc[table.index[0]:]
        for item in wanted
    }
    lines = {"NIFTY 50": longterm.lump_sum(real[NIFTY], 100000, costs, whole=False)}
    styles = {"NIFTY 50": (GREY, 1.5, [])}
    if symbol != NIFTY:
        lines[name] = longterm.lump_sum(real[symbol], 100000, costs)
        styles[name] = (WHITE, 2, [])
    if picks:
        lines["Your basket"] = longterm.basket({s: real[s] for s in picks}, 100000, costs)
        styles["Your basket"] = (BLUE, 2, [])
    show_chart(lines, styles, "Value of ₹1,00,000")
    st.caption(
        f"From {table.index[0]:%d %b %Y}. Stocks include dividends but the NIFTY 50 price index does not, "
        "so the index looks a bit weaker than it was. Picking stocks you already know did well is hindsight."
    )