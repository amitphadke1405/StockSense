import re

import altair as alt
import pandas as pd

BLUE = "#059669"      # Primary strategy line (Emerald)
WHITE = "#0F172A"     # Benchmark line (Deep Slate Ink)
GREY = "#94A3B8"      # Reference / baseline dashed line
SOFT = "#64748B"      # Subtle markers & secondary labels
GREEN = "#059669"     # Positive bars / gains
RED = "#DC2626"       # Negative bars / drawdowns

STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

[data-testid="stApp"] {
    background: radial-gradient(circle at 85% 0%, rgba(5, 150, 105, 0.05) 0%, transparent 45%),
                radial-gradient(circle at 12% 10%, rgba(15, 23, 42, 0.03) 0%, transparent 40%),
                #F6F5F2;
    color: #0F172A;
}

/* Hide default Streamlit Deploy bar & header decoration */
[data-testid="stToolbar"], [data-testid="stDecoration"] {
    display: none !important;
}

/* Typography (protecting Material Symbols icons in sidebar/expanders) */
[data-testid="stApp"] button,
[data-testid="stApp"] h2,
[data-testid="stApp"] h3,
[data-testid="stApp"] h4,
[data-testid="stApp"] p,
[data-testid="stApp"] label {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}

[data-testid="stApp"] h1 {
    font-family: 'Instrument Serif', Georgia, serif !important;
    font-weight: 400 !important;
    letter-spacing: -0.02em !important;
    color: #0F172A !important;
}

[data-testid="stIconMaterial"],
.material-symbols-rounded,
.material-icons {
    font-family: 'Material Symbols Rounded' !important;
}

.stApp p, .stApp label, .stApp h2, .stApp h3 {
    font-style: normal !important;
}

/* Fix faint Streamlit captions so bottom Limits & notes are clearly readable */
[data-testid="stCaptionContainer"],
[data-testid="stCaptionContainer"] p {
    color: #475569 !important;
    opacity: 1 !important;
    font-size: 0.85rem !important;
    line-height: 1.5 !important;
}

input, .num, [data-testid="stMetricValue"], [data-testid="stMetricValue"] *,
[data-testid="stMetricDelta"] * {
    font-family: 'JetBrains Mono', monospace !important;
    font-variant-numeric: tabular-nums;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: #FFFFFF;
    border-right: 1px solid #E5E7EB;
}
[data-testid="stHeader"] { background: transparent; height: 1.5rem; }
[data-testid="stMainBlockContainer"] { padding-top: 1.25rem; max-width: 1140px; }
[data-testid="stSidebarHeader"] { height: 2rem; margin-bottom: 0; }

/* Elevated Porcelain Cards for Metrics, Answers & Control Containers */
[data-testid="stMetric"],
.answer,
[data-testid="stVerticalBlockBorderWrapper"] > div {
    background: #FFFFFF;
    border: 1px solid #E5E7EB !important;
    border-radius: 16px !important;
    box-shadow: 0 4px 20px -4px rgba(15, 23, 42, 0.04), 0 1px 3px rgba(15, 23, 42, 0.02);
}

[data-testid="stVerticalBlockBorderWrapper"] > div {
    padding: 1.25rem 1.4rem !important;
}

[data-testid="stMetric"] {
    min-height: 7.8rem;
    padding: 1.1rem 1.25rem;
    transition: transform 0.2s ease, box-shadow 0.2s ease, border-color 0.2s ease;
}
[data-testid="stMetric"]:hover {
    transform: translateY(-2px);
    border-color: #CBD5E1 !important;
    box-shadow: 0 12px 28px -8px rgba(15, 23, 42, 0.08);
}
[data-testid="stMetricLabel"] p {
    font-size: 11.5px !important;
    font-weight: 600 !important;
    letter-spacing: 0.05em;
    text-transform: uppercase;
    color: #64748B !important;
}
[data-testid="stMetricValue"] {
    font-size: 26px !important;
    font-weight: 600 !important;
    color: #0F172A !important;
}
[data-testid="stMetricDelta"] { background: transparent !important; padding-left: 0; }

/* Primary Dark Slate & Emerald Buttons */
.stButton button[kind="primary"] {
    background: #0F172A !important;
    color: #FFFFFF !important;
    border: 1px solid #0F172A !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.25rem !important;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.14) !important;
    transition: all 0.2s ease !important;
}
.stButton button[kind="primary"]:hover {
    background: #059669 !important;
    border-color: #059669 !important;
    transform: translateY(-1px);
    box-shadow: 0 6px 18px rgba(5, 150, 105, 0.24) !important;
}
.stButton button[kind="secondary"] {
    background: #FFFFFF !important;
    color: #0F172A !important;
    border: 1px solid #D1D5DB !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.25rem !important;
}
.stButton button[kind="secondary"]:hover {
    border-color: #059669 !important;
    color: #059669 !important;
    background: #F8FAFC !important;
}

/* Segmented Pill Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 0.35rem;
    background: #EAE8E3;
    padding: 0.35rem;
    border-radius: 12px;
    border: 1px solid #DFDDD7;
    width: fit-content;
    margin-bottom: 0.5rem;
}
.stTabs [data-baseweb="tab"] {
    border-radius: 9px;
    padding: 0.45rem 1.15rem;
    font-weight: 600;
    color: #64748B;
}
.stTabs [aria-selected="true"] {
    background: #FFFFFF !important;
    color: #0F172A !important;
    box-shadow: 0 2px 8px rgba(15, 23, 42, 0.06);
}
.stTabs [data-baseweb="tab-highlight"] { display: none; }

/* Verdict Callout Card */
.answer {
    padding: 1.25rem 1.5rem;
    margin: 0.5rem 0 1.25rem;
    border-left: 4px solid #059669 !important;
    background: #FFFFFF;
}
.answer.win { border-left-color: #059669 !important; }
.answer.loss { border-left-color: #DC2626 !important; }
.answer h2 {
    margin: 0;
    padding: 0;
    font-size: 1.3rem;
    font-weight: 700;
    color: #0F172A;
}
.answer p {
    margin: 0.4rem 0 0;
    color: #475569;
    font-size: 0.95rem;
}

/* Clean Inputs & Expanders */
[data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid #E5E7EB !important;
    border-radius: 14px !important;
}
</style>
"""

RUPEE_AXIS = (
    "datum.value >= 1e7 ? '₹' + format(datum.value / 1e7, '.2~f') + 'Cr' : "
    "datum.value >= 1e5 ? '₹' + format(datum.value / 1e5, '.2~f') + 'L' : "
    "datum.value >= 1e3 ? '₹' + format(datum.value / 1e3, '.2~f') + 'K' : '₹' + datum.value"
)


def inr(value, sign=False):
    digits = str(int(round(abs(value))))
    head, tail = digits[:-3], digits[-3:]
    if head:
        tail = re.sub(r"\B(?=(\d\d)+$)", ",", head) + "," + tail
    mark = "-" if value < 0 and digits != "0" else "+" if sign else ""
    return f"{mark}₹{tail}"


def years_axis():
    return alt.X(
        "date:T",
        title=None,
        axis=alt.Axis(format="%Y", tickCount="year", grid=False, domainColor="#CBD5E1"),
    )


# styles is {name: (colour, width, dash)}
def money_chart(lines, styles, title=None):
    names = list(lines)
    low = min(s.min() for s in lines.values()) * 0.94
    top = max(s.max() for s in lines.values()) * 1.14
    colour = alt.Color(
        "line:N",
        scale=alt.Scale(domain=names, range=[styles[n][0] for n in names]),
        legend=alt.Legend(title=None, orient="top", symbolType="stroke"),
    )
    layers = []
    for idx, (name, series) in enumerate(lines.items()):
        data = pd.DataFrame({"date": series.index, "value": series.values, "line": name})
        col, width, dash = styles[name]
        if idx == 0 and not dash:
            layers.append(
                alt.Chart(data)
                .mark_area(
                    opacity=0.14,
                    color=alt.Gradient(
                        gradient="linear",
                        stops=[
                            alt.GradientStop(color=col, offset=0),
                            alt.GradientStop(color="rgba(255,255,255,0)", offset=1),
                        ],
                        x1=1,
                        x2=1,
                        y1=1,
                        y2=0,
                    ),
                )
                .encode(
                    x=years_axis(),
                    y=alt.Y("value:Q", scale=alt.Scale(zero=False, domain=[low, top])),
                )
            )
        layers.append(
            alt.Chart(data)
            .mark_line(strokeWidth=width, strokeDash=dash)
            .encode(
                x=years_axis(),
                y=alt.Y(
                    "value:Q",
                    title=title,
                    scale=alt.Scale(zero=False, domain=[low, top]),
                    axis=alt.Axis(labelExpr=RUPEE_AXIS, domain=False, tickSize=0),
                ),
                color=colour,
            )
        )

    wide = pd.DataFrame(lines).ffill()
    for name in names:
        wide[name] = wide[name].map(lambda v: "n/a" if pd.isna(v) else inr(v))
    wide = wide.rename_axis("date").reset_index()
    hover = alt.selection_point(
        fields=["date"], nearest=True, on="mouseover", empty=False, clear="mouseout"
    )
    rule = (
        alt.Chart(wide)
        .mark_rule(color="#94A3B8", strokeDash=[3, 3])
        .encode(
            x="date:T",
            opacity=alt.condition(hover, alt.value(0.85), alt.value(0)),
            tooltip=[alt.Tooltip("date:T", format="%d %b %Y")]
            + [alt.Tooltip(f"{n}:N") for n in names],
        )
        .add_params(hover)
    )
    return alt.layer(*layers, rule)


def finish(chart, height):
    return (
        chart.properties(height=height)
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelFont="JetBrains Mono",
            labelFontSize=11,
            labelColor="#64748B",
            titleFont="Plus Jakarta Sans",
            titleColor="#475569",
            labelFontStyle="normal",
            titleFontStyle="normal",
            gridColor="#E5E7EB",
            gridDash=[3, 3],
        )
        .configure_legend(labelFont="Plus Jakarta Sans", labelColor="#334155", labelFontStyle="normal")
    )