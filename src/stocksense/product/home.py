import base64

import pandas as pd
import streamlit as st

from stocksense.data.loader import load_prices
from stocksense.data.updater import update_one

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&display=swap');
.hero {border-radius: 22px; overflow: hidden; color: #f8fafc;
       background: linear-gradient(120deg, #1e1b4b, #115e59);}
.hero .words {padding: 2.2rem 2.4rem 0.8rem;}
.hero .brand {font-family: 'Fraunces', Georgia, serif; font-size: clamp(2.8rem, 6vw, 4.2rem);
              line-height: 1.1;}
.hero .tag {font-size: clamp(1.1rem, 2.2vw, 1.5rem); color: #99f6e4; margin-top: 0.4rem;}
.hero img {display: block; width: 100%; height: 120px;}
.hero .note {padding: 0.5rem 2.4rem 1rem; font-size: 0.85rem; color: #cbd5e1;}
.luck {border-radius: 18px; padding: 1.4rem 1.8rem; margin: 1.4rem 0;
       background: rgba(255,255,255,0.04); border-left: 4px solid #f5b942;}
.bar {border-radius: 8px; padding: 0.45rem 0.9rem; margin: 0.5rem 0; color: #0f172a;
      font-weight: 600;}
.steps {display: flex; flex-wrap: wrap; gap: 1rem; margin-bottom: 1.2rem;}
.steps div {flex: 1; min-width: 200px; border-top: 3px solid #2dd4bf; padding-top: 0.6rem;}
</style>
"""


def go(page):
    st.session_state["page"] = page


@st.cache_data(ttl=3600, show_spinner="Checking for new prices...")
def update_index():
    return update_one("^NSEI")


def market_line():
    try:
        update_index()
    except Exception:
        pass  # offline: show the saved prices with their date

    try:
        prices = load_prices("^NSEI")["adjusted_close_price"].dropna()
    except FileNotFoundError:
        return "", ""

    year = prices[prices.index >= prices.index.max() - pd.DateOffset(years=1)]
    low, high = year.min(), year.max()
    points = " ".join(
        f"{i * 1000 / (len(year) - 1):.1f},{110 - (value - low) / (high - low) * 100:.1f}"
        for i, value in enumerate(year)
    )
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 120" preserveAspectRatio="none">'
        f'<polygon points="0,120 {points} 1000,120" fill="#2dd4bf" opacity="0.15"/>'
        f'<polyline points="{points}" fill="none" stroke="#2dd4bf" stroke-width="2.5"/></svg>'
    )
    image = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    change = year.iloc[-1] / year.iloc[0] - 1
    note = (f"Nifty 50, past year: {year.iloc[-1]:,.0f} ({change:+.1%}), "
            f"up to {year.index[-1]:%d %b %Y}")
    return f'<img src="{image}" alt="Nifty 50 over the past year">', note


def show_home():
    chart, note = market_line()
    st.markdown(STYLE, unsafe_allow_html=True)
    st.markdown(
        '<div class="hero"><div class="words"><div class="brand">StockSense</div>'
        '<div class="tag">Let evidence guide your instinct.</div></div>'
        f'{chart}<div class="note">{note}</div></div>',
        unsafe_allow_html=True,
    )

    st.write("")
    left, right = st.columns(2)
    with left.container(border=True, height="stretch"):
        st.markdown("### Long-term investing")
        st.write("Buy, hold and see how it would have grown.")
        st.button("Explore long-term", on_click=go, args=("invest",), type="primary", width="stretch")
    with right.container(border=True, height="stretch"):
        st.markdown("### Trading")
        st.write("Test buy and sell rules: skill or luck?")
        st.button("Test a strategy", on_click=go, args=("trade",), type="primary", width="stretch")

    st.markdown(
        '<div class="luck"><h3>Can luck look like skill?</h3>'
        "<p>We tried 200 random strategies and picked the best one.</p>"
        '<div class="bar" style="width:97%;background:#f5b942">Looks convincing on its own: 97%</div>'
        '<div class="bar" style="width:40%;min-width:270px;background:#2dd4bf">'
        "After the luck check: 40%</div></div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="steps">'
        "<div><b>1. Pick a stock</b><br>Real daily prices from the Indian market.</div>"
        "<div><b>2. Test your idea</b><br>Costs and charges are included.</div>"
        "<div><b>3. Read the verdict</b><br>Compared with simply holding.</div></div>",
        unsafe_allow_html=True,
    )

    st.caption("Past results do not predict the future. This is not investment advice.")