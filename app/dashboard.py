import altair as alt
import pandas as pd
import streamlit as st

from stocksense.data.loader import load_prices
from stocksense.data.updater import update_all, update_one
from stocksense.engine.costs import Costs
from stocksense.product.answer import best_answer, past_picks
from stocksense.product.backtest import (
    STRATEGY_NAMES,
    available_symbols,
    comparison_table,
    run_backtest,
)
from stocksense.product.home import go, show_home
from stocksense.product.longview import show_longterm
from stocksense.product.ranking import rank_strategies
from stocksense.product.theme import (
    BLUE,
    GREEN,
    RED,
    SOFT,
    STYLE,
    WHITE,
    finish,
    inr,
    money_chart,
    years_axis,
)

MINE = BLUE
HOLD = WHITE

ABOUT = {
    "Buy and hold": "Buy on the first day and never sell. Every other strategy has to beat this.",
    "Moving average": "Hold while the price is above its recent average, stay in cash when below.",
    "Momentum": "Hold if the stock has been rising over the past months, otherwise stay in cash.",
    "Mean reversion": "Buy after an unusually sharp fall and sell when the price returns to its average.",
}

VERDICT_HELP = """
**Promising**: strong signs that it is more than luck, but no guarantee.  
**Uncertain**: some good signs, but luck cannot be ruled out.  
**Not enough evidence**: it made gains for its risk, but they could easily be luck.  
**No edge / No OOS edge**: no reward for the risk taken (OOS means the recent period).  
**Baseline**: buy and hold, which the others are compared with.
"""


def short_name(symbol):
    return "NIFTY 50" if symbol == "^NSEI" else symbol.removesuffix(".NS")


@st.cache_data(ttl=3600, show_spinner="Checking for new prices...")
def auto_update(symbol):
    return update_one(symbol)


def card(title, text, status="neutral"):
    cls = "answer win" if status == "win" else "answer loss" if status == "loss" else "answer"
    st.markdown(f'<div class="{cls}"><h2>{title}</h2><p>{text}</p></div>', unsafe_allow_html=True)


def num(value):
    return "n/a" if value is None or pd.isna(value) else f"{value:.2f}"


def pct(value):
    return "n/a" if value is None or pd.isna(value) else f"{value:.1%}"


def strategy_inputs(name):
    if name == "Moving average":
        days = st.number_input("Moving average days", 5, 500, 200, 10)
        return {"days": int(days)}
    if name == "Momentum":
        left, right = st.columns(2)
        lookback = left.number_input("Lookback days", 20, 500, 252, 21)
        skip = right.number_input("Skip recent days", 0, int(lookback) - 1, min(21, int(lookback) - 1))
        return {"lookback": int(lookback), "skip": int(skip)}
    if name == "Mean reversion":
        left, right = st.columns(2)
        days = left.number_input("Average window days", 5, 200, 20, 5)
        drop = right.number_input("Drop threshold (std devs)", 0.5, 5.0, 2.0, 0.25)
        return {"days": int(days), "drop": float(drop)}
    return {}


def line_colors(names):
    return alt.Color(
        "line:N",
        scale=alt.Scale(domain=names, range=[MINE, HOLD]),
        legend=alt.Legend(title=None, orient="top", symbolType="stroke"),
    )


def two_lines(mine, hold, names):
    frames = [
        pd.DataFrame({"date": series.index, "value": series.values, "line": name})
        for series, name in zip((mine, hold), names)
    ]
    return pd.concat(frames, ignore_index=True)


def value_chart(res, names, show_trades):
    chart = money_chart(
        {names[0]: res["strategy_equity"], names[1]: res["benchmark_equity"]},
        {names[0]: (MINE, 2.2, []), names[1]: (HOLD, 1.8, [])},
    )
    trades = res["trades"]
    if show_trades and not trades.empty:
        marks = trades[["date", "side", "price", "shares"]].copy()
        marks["side"] = marks["side"].str.lower()
        marks["value"] = res["strategy_equity"].reindex(marks["date"]).values
        for side, shape, filled in (("buy", "triangle-up", True), ("sell", "triangle-down", False)):
            chart += (
                alt.Chart(marks[marks["side"] == side])
                .mark_point(shape=shape, filled=filled, size=50, color=SOFT)
                .encode(
                    x="date:T",
                    y="value:Q",
                    tooltip=["date:T", "side:N", "shares:Q", alt.Tooltip("price:Q", format=",.2f")],
                )
            )
    return finish(chart, 360)


def fall_chart(res, names):
    data = two_lines(res["strategy_drawdown"], res["benchmark_drawdown"], names)
    return (
        alt.Chart(data)
        .mark_area(opacity=0.22, line=True)
        .encode(
            x=years_axis(),
            y=alt.Y("value:Q", title="Below the peak", stack=None, axis=alt.Axis(format="%")),
            color=line_colors(names),
            tooltip=["date:T", "line:N", alt.Tooltip("value:Q", format=".1%")],
        )
        .properties(height=220)
    )


def show_backtest(res):
    mine = res["strategy_metrics"]
    hold = res["benchmark_metrics"]
    is_hold = res["strategy_name"] == "Buy and hold"

    if is_hold:
        card("This is the baseline", "Compare any other strategy against these numbers.", status="neutral")
    else:
        won = mine["sharpe"] > hold["sharpe"]
        title = f"{res['strategy_name']} {'beat' if won else 'did not beat'} buy and hold"
        card(
            title,
            f"It grew {pct(mine['cagr'])} a year. Judged on return for the risk taken. Luck check: {res['verdict'].lower()}.",
            status="win" if won else "loss",
        )

    def gap(key, text):
        if is_hold:
            return None
        return text(mine[key] - hold[key]) + " vs buy and hold"

    one, two, three = st.columns(3)
    one.metric(
        "Final value",
        inr(mine["final_value"]),
        gap("final_value", lambda d: inr(d, sign=True)),
        border=True,
    )
    two.metric(
        "Yearly growth",
        pct(mine["cagr"]),
        gap("cagr", lambda d: f"{d * 100:+.1f} points"),
        border=True,
        help="CAGR: the steady yearly rate that gives the same final value.",
    )
    three.metric(
        "Worst fall",
        pct(mine["max_drawdown"]),
        gap("max_drawdown", lambda d: f"{d * 100:+.1f} points"),
        border=True,
        help="The biggest drop from a peak. Closer to zero is better.",
    )

    names = [res["strategy_name"] if not is_hold else "Your run", "Buy and hold (benchmark)"]
    with st.container(border=True):
        st.subheader("Account Value (INR)")
        show_trades = st.toggle("Show buys and sells", help="Filled triangle: buy. Hollow triangle: sell.")
        st.altair_chart(value_chart(res, names, show_trades), width="stretch")
        st.subheader("Drawdown from Peak")
        st.altair_chart(finish(fall_chart(res, names), 220), width="stretch")

    with st.container(border=True):
        st.subheader("Results vs. Buy and Hold")
        st.dataframe(comparison_table(res), width="stretch", hide_index=True)

    with st.expander("Skill or Luck Check"):
        st.caption(VERDICT_HELP)
        m1, m2, m3 = st.columns(3)
        m1.metric("Verdict", "Baseline" if is_hold else res["verdict"])
        m2.metric(
            "Trials for stock",
            str(res["trials_count"]),
            help="How many setups have been tried on this stock. More tries make a lucky one more likely.",
        )
        m3.metric(
            "Deflated Sharpe (DSR)",
            pct(res["dsr"]),
            help="Confidence that the result is real, after allowing for all the tries.",
        )
        m4, m5, m6 = st.columns(3)
        m4.metric(
            "Picking risk (PBO)",
            pct(res["pbo"]),
            help="How often the best past performer in a group ended up below average later. It judges the picking, not this strategy alone.",
        )
        ci = "n/a" if pd.isna(res["ci_low"]) else f"{res['ci_low']:.2f} to {res['ci_high']:.2f}"
        m5.metric(
            "95% Sharpe CI",
            ci,
            help="Sharpe is return per unit of risk. This is its likely range.",
        )
        m6.metric("Single-trial PSR", pct(res["psr"]))
        st.caption(f"Best Sharpe expected from luck alone: {num(res['expected_max_sharpe'])}")

    with st.expander("Trades"):
        trades = res["trades"]
        if trades.empty:
            st.info("No trades were made in this period.")
        else:
            st.dataframe(trades.drop(columns="symbol"), width="stretch", hide_index=True)


def show_ranking(result, past):
    card(*best_answer(result["table"]))

    with st.container(border=True):
        st.subheader("Would picking the winner have worked?")
        if past is None:
            st.info("This stock does not have enough history for the year by year test.")
        else:
            one, two, three = st.columns(3)
            one.metric("Switching to the past winner", inr(past["picked"]), border=True)
            two.metric("Just holding", inr(past["held"]), border=True)
            three.metric("Years it beat holding", f"{past['wins']} of {past['years']}", border=True)
            st.caption(
                f"Each year the strategy is chosen using only the 5 years before it. "
                f"Chosen on the latest 5 years: {past['now']}. This is history, not advice."
            )

    with st.container(border=True):
        st.subheader("All strategies")
        st.caption(
            f"Judged on {result['oos_start'].date()} to {result['oos_end'].date()}. "
            f"Trials counted: {result['n_trials']}. Picking risk (PBO): {pct(result['pbo'])}."
        )
        if result["pbo"] is not None and result["pbo"] >= 0.5:
            st.warning("The best-looking strategy on past data often did worse afterwards.")

        st.caption(
            f"Today's signal uses the close of {result['oos_end']:%d %b %Y}, "
            "to be traded at the next day's open. Trust it only as much as its verdict."
        )
        table = result["table"]
        bars = (
            alt.Chart(table[["strategy", "oos_sharpe"]])
            .mark_bar(cornerRadiusEnd=5)
            .encode(
                x=alt.X("oos_sharpe:Q", title="Sharpe in the recent period (higher is better)"),
                y=alt.Y("strategy:N", sort="-x", title=None),
                color=alt.condition(alt.datum.oos_sharpe > 0, alt.value(GREEN), alt.value(RED)),
                tooltip=["strategy:N", alt.Tooltip("oos_sharpe:Q", format=".2f")],
            )
        )
        st.altair_chart(finish(bars, 210), width="stretch")

        shown = pd.DataFrame(
            {
                "Strategy": table["strategy"],
                "Verdict": table["verdict"],
                "Today's signal": table["today"],
                "Recent Sharpe": table["oos_sharpe"].map(num),
                "Recent growth": table["oos_cagr"].map(pct),
                "Worst fall": table["oos_max_drawdown"].map(pct),
                "Earlier Sharpe": table["is_sharpe"].map(num),
                "DSR": table["dsr"].map(pct),
                "95% CI": [
                    "n/a" if pd.isna(low) else f"{low:.2f} to {high:.2f}"
                    for low, high in zip(table["ci_low"], table["ci_high"])
                ],
                "Trades": table["total_trades"],
                "Warnings": table["warnings"],
            }
        )
        shown.loc[shown["Strategy"] == "Buy and hold", ["Verdict", "Warnings"]] = ["Baseline", ""]
        st.caption(VERDICT_HELP)
        st.dataframe(shown, width="stretch", hide_index=True)


st.set_page_config(page_title="StockSense", page_icon="📈", layout="wide")
st.markdown(STYLE, unsafe_allow_html=True)

symbols = available_symbols()
if not symbols:
    st.error("No local stock data found. Run scripts/download_data.py first.")
    st.stop()

page = st.session_state.get("page", "home")
if page == "home":
    show_home()
    st.stop()

with st.sidebar:
    st.button("Home", on_click=go, args=("home",), width="stretch")
    st.header("Setup")
    start_at = symbols.index("RELIANCE.NS") if "RELIANCE.NS" in symbols else 0
    symbol = st.selectbox("Stock", symbols, index=start_at, format_func=short_name)
    cash = 100000.0
    if page == "trade":
        cash = st.number_input("Starting cash (INR)", min_value=1000.0, value=100000.0, step=10000.0)

    with st.expander("Broker costs"):
        brokerage_pct = st.number_input("Brokerage (%)", 0.0, 2.0, 0.0, 0.01)
        dp_charge = st.number_input("DP charge per sell (INR)", 0.0, 200.0, 20.0, 5.0)
        slippage_pct = st.number_input(
            "Slippage (%)",
            0.0,
            2.0,
            0.05,
            0.01,
            help="The gap between the price you expect and the price you get.",
        )
        st.caption("Government and exchange charges are added automatically.")

    with st.expander("Update prices"):
        if st.button("Refresh selected stock", width="stretch"):
            with st.spinner(f"Updating {short_name(symbol)}..."):
                status = update_one(symbol)
            st.info(f"{short_name(symbol)}: {status}")
        if st.button("Refresh all stocks", width="stretch"):
            with st.spinner("Updating all stocks..."):
                results = update_all()
            updated = sum(1 for msg in results.values() if msg.startswith(("added", "re-downloaded")))
            st.info(f"Checked {len(results)} stocks, updated {updated}.")

costs = Costs(brokerage_pct=brokerage_pct, dp_charge=dp_charge, slippage_pct=slippage_pct)
try:
    auto_update(symbol)
except Exception:
    st.warning("Could not check for new prices, so saved data is being used.")
prices = load_prices(symbol)
first_day = prices.index.min().date()
last_day = prices.index.max().date()

# Elevated Page Header Banner
st.markdown(
    f'<div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:16px; '
    f'padding:1.15rem 1.5rem; margin-bottom:1.25rem; display:flex; flex-wrap:wrap; '
    f'justify-content:space-between; align-items:center; gap:1rem; '
    f'box-shadow:0 4px 16px -6px rgba(15,23,42,0.04);">'
    f'<div><h1 style="margin:0; padding:0; font-size:2.1rem; line-height:1.1;">StockSense</h1>'
    f'<div style="color:#475569; font-size:0.88rem; margin-top:0.2rem;">'
    f'{short_name(symbol)}, prices up to {last_day:%d %b %Y}</div></div>'
    f'<div class="num" style="background:#ECFDF5; color:#059669; border:1px solid #A7F3D0; '
    f'padding:0.35rem 0.85rem; border-radius:999px; font-size:0.82rem; font-weight:600;">'
    f'{short_name(symbol)}</div></div>',
    unsafe_allow_html=True,
)

if page == "invest":
    show_longterm(symbol, prices, symbols, costs, short_name, auto_update)
    st.markdown(
        '<div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; '
        'padding:0.85rem 1.2rem; margin-top:1.5rem; color:#475569; font-size:0.84rem;">'
        "Limits: stock values include reinvested dividends, the NIFTY 50 line does not. "
        "Past results do not predict the future, and this is not investment advice."
        "</div>",
        unsafe_allow_html=True,
    )
    st.stop()

backtest_tab, ranking_tab = st.tabs(["Backtest", "Strategy Ranking"])

with backtest_tab:
    with st.container(border=True):
        strategy_name = st.selectbox("Strategy", STRATEGY_NAMES)
        st.caption(ABOUT[strategy_name])
        params = strategy_inputs(strategy_name)

        left, right = st.columns(2)
        five_years_ago = max(first_day, (prices.index.max() - pd.DateOffset(years=5)).date())
        start_date = left.date_input("Start date", value=five_years_ago, min_value=first_day, max_value=last_day)
        end_date = right.date_input("End date", value=last_day, min_value=first_day, max_value=last_day)

        settings = (
            symbol,
            strategy_name,
            params,
            cash,
            start_date,
            end_date,
            brokerage_pct,
            dp_charge,
            slippage_pct,
            last_day,
        )

        run_bt = st.button("Run", type="primary")

    if run_bt:
        try:
            with st.spinner("Running the backtest and luck checks..."):
                st.session_state["backtest_result"] = run_backtest(
                    symbol=symbol,
                    strategy_name=strategy_name,
                    params=params,
                    cash=float(cash),
                    start=str(start_date),
                    end=str(end_date),
                    costs=costs,
                )
                st.session_state["backtest_settings"] = settings
        except ValueError as err:
            st.error(str(err))

    if st.session_state.get("backtest_settings") == settings:
        show_backtest(st.session_state["backtest_result"])
    else:
        st.info("Choose your settings and press Run.")

with ranking_tab:
    with st.container(border=True):
        st.write("See how all the strategies did on this stock in the most recent period.")
        rank_settings = (symbol, cash, brokerage_pct, dp_charge, slippage_pct, last_day)
        run_rk = st.button("Run ranking", type="primary")

    if run_rk:
        try:
            with st.spinner(f"Ranking strategies on {short_name(symbol)}..."):
                st.session_state["ranking_result"] = rank_strategies(
                    prices=prices,
                    symbol=symbol,
                    cash=float(cash),
                    costs=costs,
                )
                try:
                    st.session_state["past_picks"] = past_picks(prices, symbol, float(cash), costs)
                except ValueError:
                    st.session_state["past_picks"] = None
                st.session_state["ranking_settings"] = rank_settings
        except ValueError as err:
            st.error(str(err))

    if st.session_state.get("ranking_settings") == rank_settings:
        show_ranking(st.session_state["ranking_result"], st.session_state["past_picks"])

st.markdown(
    '<div style="background:#FFFFFF; border:1px solid #E5E7EB; border-radius:12px; '
    'padding:0.85rem 1.2rem; margin-top:1.5rem; color:#475569; font-size:0.84rem;">'
    "Limits: idle cash earns nothing, one stock per run, prices include reinvested dividends. "
    "Past results do not predict the future, and this is not investment advice."
    "</div>",
    unsafe_allow_html=True,
)