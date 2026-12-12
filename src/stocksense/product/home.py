import base64

import pandas as pd
import streamlit as st

from stocksense.data.loader import load_prices
from stocksense.data.updater import update_one

STYLE = """
<style>
[data-testid="stMainBlockContainer"] { max-width: 1120px; padding-top: 1.25rem; }

/* Clean Top Header (No non-working tabs) */
.editorial-nav {
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    padding-bottom: 1.15rem; margin-bottom: 2rem;
    border-bottom: 1px solid #E5E3DD;
    gap: 1rem;
}
.brand-cluster { display: flex; align-items: center; gap: 0.75rem; }
.brand-sq {
    width: 38px; height: 38px; border-radius: 10px;
    background: #0F172A;
    display: flex; align-items: center; justify-content: center;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.12);
}
.brand-wordmark {
    font-family: 'Instrument Serif', Georgia, serif !important;
    font-size: 2.4rem; color: #0F172A; line-height: 1;
}
.live-ticker-pill {
    display: inline-flex; align-items: center; gap: 0.5rem;
    background: #FFFFFF; border: 1px solid #E5E7EB;
    padding: 0.4rem 0.9rem; border-radius: 999px;
    font-size: 0.78rem; font-weight: 600; color: #0F172A;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.03);
}
.emerald-dot {
    width: 7px; height: 7px; border-radius: 50%; background: #059669;
    box-shadow: 0 0 0 3px rgba(5, 150, 105, 0.16);
}

/* Editorial Hero Section */
.eyebrow-pill {
    display: inline-flex; align-items: center; gap: 0.5rem;
    background: #ECEAE4; border: 1px solid #DFDDD6;
    color: #64748B; padding: 0.32rem 0.85rem; border-radius: 999px;
    font-family: 'JetBrains Mono', monospace !important;
    font-size: 0.72rem; font-weight: 500; letter-spacing: 0.07em;
    margin-bottom: 1.1rem;
}
.eyebrow-dot { width: 6px; height: 6px; border-radius: 50%; background: #D97706; }

.hero-display {
    font-family: 'Instrument Serif', Georgia, serif !important;
    font-size: clamp(2.85rem, 5.5vw, 4.35rem);
    font-weight: 400;
    line-height: 1.04;
    letter-spacing: -0.025em;
    color: #0F172A;
    margin: 0 0 1rem 0;
}
.hero-display em {
    font-family: 'Instrument Serif', Georgia, serif !important;
    font-style: italic !important;
    color: #059669;
}
.hero-subcopy {
    font-size: 1.08rem;
    line-height: 1.6;
    color: #475569;
    max-width: 640px;
    margin: 0 0 1.65rem 0;
}

/* Market Chart Card */
.market-card {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 18px;
    padding: 1.25rem 1.5rem 1rem;
    margin: 1.75rem 0 1.5rem;
    box-shadow: 0 10px 30px -10px rgba(15, 23, 42, 0.05);
}
.chart img { display: block; width: 100%; height: 150px; }
.note {
    font-size: 0.85rem; color: #475569; margin-top: 0.65rem;
    padding-top: 0.65rem; border-top: 1px solid #F1F5F9;
}

/* Dual Feature Cards */
.st-key-invest_card, .st-key-trade_card {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 18px;
    padding: 1.5rem 1.65rem;
    min-height: 225px;
    box-shadow: 0 8px 24px -8px rgba(15, 23, 42, 0.04);
    transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}
.st-key-invest_card:hover, .st-key-trade_card:hover {
    border-color: #059669;
    transform: translateY(-2px);
    box-shadow: 0 14px 32px -10px rgba(15, 23, 42, 0.08);
}
.icon-chip {
    width: 40px; height: 40px; border-radius: 11px;
    display: flex; align-items: center; justify-content: center;
    margin-bottom: 0.85rem;
}
.chip-emerald { background: #ECFDF5; color: #059669; border: 1px solid #A7F3D0; }
.chip-slate { background: #F1F5F9; color: #0F172A; border: 1px solid #CBD5E1; }

/* Luck Banner */
.luck {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-left: 4px solid #D97706;
    border-radius: 18px;
    padding: 1.4rem 1.75rem;
    margin: 1.4rem 0;
    display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between;
    gap: 1.5rem;
    box-shadow: 0 8px 24px -8px rgba(15, 23, 42, 0.04);
}
.luck b { font-size: 1.08rem; color: #0F172A; }
.luck span { color: #64748B; font-size: 0.88rem; }
.luck-pair { display: flex; flex-wrap: wrap; gap: 2.25rem; align-items: center; }
.luck-stat { min-width: 165px; }
.luck .num { font-size: 2rem; font-weight: 600; line-height: 1.15; }
.bar-bg {
    width: 100%; height: 6px; background: #F1F5F9;
    border-radius: 999px; margin: 0.4rem 0 0.3rem; overflow: hidden;
}
.bar-amber { width: 97%; height: 100%; background: #D97706; border-radius: 999px; }
.bar-emerald { width: 40%; height: 100%; background: #059669; border-radius: 999px; }

/* 3-Step Strip */
.steps {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr));
    gap: 1rem; padding: 0.25rem 0 1.25rem; font-size: 0.9rem; color: #64748B;
}
.step-item {
    background: #FFFFFF;
    border: 1px solid #E5E7EB;
    border-radius: 14px;
    padding: 1.15rem 1.35rem;
    box-shadow: 0 2px 10px rgba(15, 23, 42, 0.02);
}
.steps b { display: block; color: #0F172A; font-size: 0.96rem; margin-bottom: 0.25rem; }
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
        return "", "", "—"

    year = prices[prices.index >= prices.index.max() - pd.DateOffset(years=1)]
    low, high = year.min(), year.max()
    coords = [
        (i * 1000 / (len(year) - 1), 130 - (value - low) / (high - low) * 110)
        for i, value in enumerate(year)
    ]
    points = " ".join(f"{x:.1f},{y:.1f}" for x, y in coords)
    last_x, last_y = coords[-1]
    change = year.iloc[-1] / year.iloc[0] - 1
    # Always use cohesive Emerald palette so the hero chart stays motivating & elegant
    stroke = "#059669"

    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 150" preserveAspectRatio="none">'
        "<defs>"
        '<linearGradient id="indexFill" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{stroke}" stop-opacity="0.18"/>'
        f'<stop offset="100%" stop-color="{stroke}" stop-opacity="0.0"/>'
        "</linearGradient>"
        "</defs>"
        '<line x1="0" y1="35" x2="1000" y2="35" stroke="#F1F5F9" stroke-dasharray="4 4"/>'
        '<line x1="0" y1="82" x2="1000" y2="82" stroke="#F1F5F9" stroke-dasharray="4 4"/>'
        '<line x1="0" y1="130" x2="1000" y2="130" stroke="#F1F5F9" stroke-dasharray="4 4"/>'
        f'<polygon points="0,150 {points} 1000,150" fill="url(#indexFill)"/>'
        f'<polyline points="{points}" fill="none" stroke="{stroke}" stroke-width="2.4" stroke-linejoin="round"/>'
        f'<circle cx="{last_x:.1f}" cy="{last_y:.1f}" r="4.5" fill="{stroke}"/>'
        "</svg>"
    )
    image = "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()
    latest_str = f"{year.iloc[-1]:,.0f}"
    note = (
        f'Nifty 50, past year: <span class="num" style="color:#0F172A; font-weight:600;">{latest_str}</span> '
        f'<span class="num" style="color:{stroke}; font-weight:600;">{change:+.1%}</span>, '
        f"up to {year.index[-1]:%d %b %Y}"
    )
    return f'<img src="{image}" alt="Nifty 50 over the past year">', note, latest_str


def show_home():
    chart, note, latest_str = market_line()
    st.markdown(STYLE, unsafe_allow_html=True)

    # Clean Top Header
    st.markdown(
        '<div class="editorial-nav">'
        '<div class="brand-cluster">'
        '<div class="brand-sq">'
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round">'
        '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"></polyline>'
        '<polyline points="16 7 22 7 22 13"></polyline>'
        "</svg></div>"
        '<span class="brand-wordmark">StockSense</span>'
        "</div>"
        f'<div class="live-ticker-pill"><span class="emerald-dot"></span>NSE · NIFTY 50 '
        f'<span class="num" style="color:#059669;">{latest_str}</span></div>'
        "</div>"
        '<div class="eyebrow-pill"><span class="eyebrow-dot"></span>INDIAN EQUITIES · EMPIRICAL EVIDENCE</div>'
        '<div class="hero-display">Let evidence guide your <em>instinct.</em></div>'
        '<p class="hero-subcopy">Separate genuine compounding and disciplined rules from statistical noise. '
        "Audit Indian equities with real transaction friction, walk-forward validation, and multiple-testing checks.</p>",
        unsafe_allow_html=True,
    )

    #Hero Dual CTAs
    cta1, cta2, _ = st.columns([1.2, 1.1, 2.7], gap="small")
    cta1.button("Explore long-term  →", on_click=go, args=("invest",), type="primary", width="stretch")
    cta2.button("Test a strategy", on_click=go, args=("trade",), type="secondary", width="stretch")

    #Nifty 50 Card
    st.markdown(
        f'<div class="market-card"><div class="chart">{chart}</div><div class="note">{note}</div></div>',
        unsafe_allow_html=True,
    )

    left, right = st.columns(2, gap="medium")
    with left.container(key="invest_card"):
        st.markdown(
            '<div class="icon-chip chip-emerald">'
            '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"/>'
            "</svg></div>",
            unsafe_allow_html=True,
        )
        st.markdown("#### Long-term investing")
        st.write("Buy, hold and see how it would have grown.")
        st.button("Explore long-term", key="btn_card_invest", on_click=go, args=("invest",), type="primary", width="stretch")

    with right.container(key="trade_card"):
        st.markdown(
            '<div class="icon-chip chip-slate">'
            '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/>'
            "</svg></div>",
            unsafe_allow_html=True,
        )
        st.markdown("#### Trading")
        st.write("Test buy and sell rules: skill or luck?")
        st.button("Test a strategy", key="btn_card_trade", on_click=go, args=("trade",), type="primary", width="stretch")

    # Luck Comparison Banner
    st.markdown(
        '<div class="luck">'
        "<div><b>Can luck look like skill?</b><br>"
        "<span>The best of 200 random strategies, checked two ways.</span></div>"
        '<div class="luck-pair">'
        '<div class="luck-stat"><div class="num" style="color:#D97706">97%</div>'
        '<div class="bar-bg"><div class="bar-amber"></div></div>'
        "<span>confidence when judged alone</span></div>"
        '<div class="luck-stat"><div class="num" style="color:#059669">40%</div>'
        '<div class="bar-bg"><div class="bar-emerald"></div></div>'
        "<span>after counting all 200 tries</span></div>"
        "</div></div>"
        '<div class="steps">'
        '<div class="step-item"><b>1. Pick a stock</b>Real daily prices from the Indian market.</div>'
        '<div class="step-item"><b>2. Test your idea</b>Costs and charges are included.</div>'
        '<div class="step-item"><b>3. Read the verdict</b>Compared with simply holding.</div></div>',
        unsafe_allow_html=True,
    )

    st.caption("Past results do not predict the future. This is not investment advice.")