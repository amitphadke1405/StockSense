from html import escape
from pathlib import Path

import pandas as pd

from stocksense.metrics.metrics import cagr, drawdown, max_drawdown, sharpe, turnover, volatility

COLORS = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd", "#ff7f0e"]
WIDTH = 900
HEIGHT = 300

STYLE = """
body { font-family: "Segoe UI", Arial, sans-serif; max-width: 960px; margin: 24px auto; padding: 0 16px; color: #222; }
h1 { margin-bottom: 4px; }
h2 { margin-top: 32px; }
.sub { color: #666; margin-top: 0; }
table { border-collapse: collapse; width: 100%; font-size: 14px; }
th, td { border-bottom: 1px solid #ddd; padding: 6px 8px; text-align: right; }
th:first-child, td:first-child { text-align: left; }
th { background: #f5f5f5; }
.legend span { margin-right: 18px; font-size: 14px; }
.dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; }
svg { width: 100%; height: auto; }
.note { background: #fff8e1; border-left: 4px solid #f0b400; padding: 10px 14px; margin-top: 32px; font-size: 14px; }
"""


def rupees(value):
    digits = str(int(round(value)))
    groups = []
    rest = digits[:-3]
    while rest:
        groups.insert(0, rest[-2:])
        rest = rest[:-2]
    return "₹" + ",".join(groups + [digits[-3:]])


def percent(value):
    if pd.isna(value):
        return "n/a"
    return f"{value:.1%}"


def line_chart(lines, label):
    left, right, top, bottom = 75, 15, 10, 25
    values = pd.concat(lines.values())
    low, high = values.min(), values.max()
    if high == low:
        high = low + 1
    first, last = values.index.min(), values.index.max()
    span = max((last - first).days, 1)

    def x(date):
        return left + (date - first).days / span * (WIDTH - left - right)

    def y(value):
        return top + (high - value) / (high - low) * (HEIGHT - top - bottom)

    parts = [f'<svg viewBox="0 0 {WIDTH} {HEIGHT}" xmlns="http://www.w3.org/2000/svg">']
    for k in range(5):
        value = low + (high - low) * k / 4
        parts.append(f'<line x1="{left}" x2="{WIDTH - right}" y1="{y(value):.1f}" y2="{y(value):.1f}" stroke="#ddd"/>')
        parts.append(f'<text x="{left - 6}" y="{y(value) + 4:.1f}" text-anchor="end" font-size="11" fill="#555">{label(value)}</text>')
    for date in (first, last):
        anchor = "start" if date == first else "end"
        parts.append(f'<text x="{x(date):.1f}" y="{HEIGHT - 6}" text-anchor="{anchor}" font-size="11" fill="#555">{date:%b %Y}</text>')
    for color, series in zip(COLORS, lines.values()):
        points = " ".join(f"{x(d):.1f},{y(v):.1f}" for d, v in series.items())
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="1.5"/>')
    parts.append("</svg>")
    return "".join(parts)


def metrics_row(name, engine, table):
    total = table["total"]
    invested = (table["holdings"] > 0).mean()
    return {
        "Strategy": escape(name),
        "Final value": rupees(total.iloc[-1]),
        "Yearly growth": percent(cagr(total)),
        "Volatility": percent(volatility(total)),
        "Sharpe": "n/a" if pd.isna(sharpe(total)) else f"{sharpe(total):.2f}",
        "Worst fall": percent(max_drawdown(total)),
        "Trades": engine.trades_made,
        "Costs paid": rupees(engine.charges_paid),
        "Turnover": f"{turnover(engine.traded_value, total):.2f}",
        "Time invested": f"{invested:.0%}",
    }


def make_report(runs, title, path):
    rows = [metrics_row(name, engine, table) for name, engine, table in runs]
    equity = {name: table["total"] for name, engine, table in runs}
    falls = {name: drawdown(table["total"]) for name, engine, table in runs}

    first_table = runs[0][2]
    start, end = first_table.index[0], first_table.index[-1]
    subtitle = f"{start:%d %b %Y} to {end:%d %b %Y}, starting with {rupees(first_table['total'].iloc[0])}"

    head = "".join(f"<th>{key}</th>" for key in rows[0])
    body = "".join(
        "<tr>" + "".join(f"<td>{value}</td>" for value in row.values()) + "</tr>"
        for row in rows
    )
    legend = "".join(
        f'<span><span class="dot" style="background:{color}"></span>{escape(name)}</span>'
        for color, name in zip(COLORS, equity)
    )

    page = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{escape(title)}</title>
<style>{STYLE}</style>
</head>
<body>
<h1>{escape(title)}</h1>
<p class="sub">{subtitle}</p>
<h2>Results</h2>
<table><tr>{head}</tr>{body}</table>
<h2>Account value</h2>
<div class="legend">{legend}</div>
{line_chart(equity, rupees)}
<h2>Fall from the previous peak</h2>
<div class="legend">{legend}</div>
{line_chart(falls, lambda v: f"{v:.0%}")}
<p class="note">This is a backtest on past prices for one stock over one period. It describes the past and does not predict the future, and it is not investment advice. Trading costs and slippage are included, and cash earns nothing while a strategy is out of the market. Results can change a lot with a different start date or a different stock.</p>
</body>
</html>"""
    Path(path).write_text(page, encoding="utf-8")