"""
Market Pulse - a responsive multi-filter stock, index, ETF, crypto & FX dashboard built on yfinance.

Run:  streamlit run app.py
"""

import html
from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import analytics as an
from config import INDICATORS, INTERVALS, MARKETS, PERIODS, PERIODS_PER_YEAR, UNIVERSE
from data import load_dividends, load_financials, load_many_info, load_prices

PRIMARY_BLUE = "#0673F9"
ACCENT_AMBER = "#F59E0B"
DARK_BG = "#16191D"
DARKER_BG = "#0B0C0E"

st.set_page_config(
    page_title="Market Pulse",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="auto",
)

PALETTE = [
    PRIMARY_BLUE,
    "#f97316",
    "#16a34a",
    "#db2777",
    "#7c3aed",
    "#0891b2",
    "#ca8a04",
    "#dc2626",
    "#4b5563",
    "#65a30d",
]
UP, DOWN = "#16a34a", "#dc2626"
PLOTLY_CFG = {
    "displaylogo": False,
    "responsive": True,
    "scrollZoom": False,
    "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
}

st.markdown(
    f"""
    <style>
      html, body, [data-testid="stAppViewContainer"] {{
        overflow-x: hidden;
      }}
      .block-container {{
        padding-top: 2.2rem;
        padding-bottom: 2.5rem;
      }}

      /* Hero Header */
      .mp-hero {{
        background: linear-gradient(125deg, {DARKER_BG} 0%, {DARK_BG} 62%, #10233f 100%);
        border-radius: 14px;
        padding: 20px 24px;
        margin-bottom: 12px;
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 14px;
        flex-wrap: wrap;
        border: 1px solid rgba(255, 255, 255, 0.08);
      }}
      .mp-kicker {{
        color: {ACCENT_AMBER};
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        margin-bottom: 4px;
      }}
      .mp-title {{
        color: #ffffff !important;
        font-size: clamp(1.4rem, 3vw, 2.05rem);
        font-weight: 800;
        line-height: 1.15;
        margin: 0;
      }}
      .mp-sub {{
        color: #aab2bf;
        font-size: 0.9rem;
        margin-top: 4px;
      }}
      .mp-pills {{
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
        align-items: center;
      }}
      .mp-pill {{
        background: rgba(255, 255, 255, 0.08);
        border: 1px solid rgba(255, 255, 255, 0.14);
        color: #e5e7eb;
        font-size: 0.78rem;
        font-weight: 600;
        padding: 5px 10px;
        border-radius: 999px;
        white-space: nowrap;
      }}
      .mp-mobile-tip {{
        display: none;
        font-size: 0.8rem;
        color: #6b7280;
        margin: 2px 0 8px;
      }}

      /* Responsive KPI Card Grid */
      .mp-kpi-grid {{
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
        gap: 10px;
        margin: 6px 0 14px;
      }}
      .mp-kpi-card {{
        background: rgba(127, 127, 127, 0.06);
        border: 1px solid rgba(127, 127, 127, 0.2);
        border-radius: 12px;
        padding: 12px 14px;
        min-width: 0;
      }}
      .mp-kpi-label {{
        font-size: 0.78rem;
        font-weight: 600;
        opacity: 0.78;
        white-space: nowrap;
        overflow: hidden;
        text-overflow: ellipsis;
        margin-bottom: 4px;
      }}
      .mp-kpi-val {{
        font-size: clamp(1.1rem, 2.2vw, 1.45rem);
        font-weight: 700;
        line-height: 1.2;
        margin-bottom: 4px;
        word-break: break-word;
      }}
      .mp-kpi-delta {{
        font-size: 0.78rem;
        font-weight: 600;
        display: inline-block;
        padding: 2px 7px;
        border-radius: 6px;
      }}
      .mp-kpi-up {{
        color: #15803d;
        background: rgba(22, 163, 74, 0.12);
      }}
      .mp-kpi-down {{
        color: #b91c1c;
        background: rgba(220, 38, 38, 0.12);
      }}
      .mp-kpi-neutral {{
        opacity: 0.75;
        background: rgba(127, 127, 127, 0.12);
      }}

      /* Touch-friendly Tabs & Controls */
      div[data-baseweb="tab-list"] {{
        overflow-x: auto;
        flex-wrap: nowrap;
        -webkit-overflow-scrolling: touch;
        scrollbar-width: none;
        gap: 4px;
      }}
      div[data-baseweb="tab-list"]::-webkit-scrollbar {{
        display: none;
      }}
      button[data-baseweb="tab"] {{
        white-space: nowrap;
        flex-shrink: 0;
        min-height: 42px;
        padding-left: 12px !important;
        padding-right: 12px !important;
      }}
      div[role="radiogroup"] {{
        flex-wrap: wrap;
        gap: 6px;
      }}
      div[data-testid="stMetric"] {{
        background: rgba(127, 127, 127, 0.06);
        border: 1px solid rgba(127, 127, 127, 0.18);
        border-radius: 10px;
        padding: 10px 14px;
      }}

      /* Footer */
      .mp-foot {{
        margin-top: 28px;
        padding: 14px 4px;
        border-top: 1px solid rgba(127, 127, 127, 0.22);
        color: #6b7280;
        font-size: 0.82rem;
        text-align: center;
      }}

      /* Mobile Breakpoint */
      @media (max-width: 768px) {{
        .block-container {{
          padding-top: 1.25rem !important;
          padding-left: 0.8rem !important;
          padding-right: 0.8rem !important;
        }}
        .mp-hero {{
          padding: 15px 16px;
          border-radius: 12px;
        }}
        .mp-sub {{
          font-size: 0.82rem;
        }}
        .mp-mobile-tip {{
          display: block;
        }}
        .mp-kpi-grid {{
          grid-template-columns: repeat(2, minmax(0, 1fr));
          gap: 8px;
        }}
        .mp-kpi-card {{
          padding: 10px 11px;
        }}
        button, [data-baseweb="select"], input {{
          font-size: 16px !important;
        }}
      }}
    </style>
    """,
    unsafe_allow_html=True,
)


def label(t: str) -> str:
    return f"{t} · {UNIVERSE[t][0]}" if t in UNIVERSE else t


def render_kpi_grid(cards: list[dict]) -> None:
    """Render a responsive CSS grid of KPI cards that adapts from desktop to 2-col mobile."""
    items = []
    for c in cards:
        title_txt = html.escape(str(c["label"]))
        val_txt = html.escape(str(c["value"]))
        delta_txt = html.escape(str(c.get("delta", "")))
        tone = c.get("tone", "neutral")
        cls = (
            "mp-kpi-up"
            if tone == "up"
            else "mp-kpi-down"
            if tone == "down"
            else "mp-kpi-neutral"
        )
        delta_html = f'<div class="mp-kpi-delta {cls}">{delta_txt}</div>' if delta_txt else ""
        tip = html.escape(str(c.get("help", "")))
        title_attr = f' title="{tip}"' if tip else ""
        items.append(
            f'<div class="mp-kpi-card"{title_attr}>'
            f'<div class="mp-kpi-label">{title_txt}</div>'
            f'<div class="mp-kpi-val">{val_txt}</div>'
            f"{delta_html}</div>"
        )
    st.markdown(f'<div class="mp-kpi-grid">{"".join(items)}</div>', unsafe_allow_html=True)


def apply_mobile_chart_layout(fig: go.Figure, height: int, **kwargs) -> go.Figure:
    fig.update_layout(
        height=height,
        dragmode=False,
        margin=dict(l=8, r=8, t=42, b=10),
        font=dict(size=12),
        **kwargs,
    )
    return fig


def resample_monthly_returns(series: pd.Series) -> pd.Series:
    clean = series.dropna()
    if clean.empty:
        return pd.Series(dtype=float)
    try:
        m_last = clean.resample("ME").last()
    except ValueError:
        m_last = clean.resample("M").last()
    return m_last.pct_change().dropna() * 100


# =====================================================================
# Sidebar filters
# =====================================================================
sb = st.sidebar
sb.title("📈 Market Pulse")
sb.caption("Data: Yahoo Finance via `yfinance`")

sb.subheader("1. Universe")
markets = sb.multiselect("Market", MARKETS, default=["US Equities", "Indices"])
sector_opts = sorted({v[2] for v in UNIVERSE.values() if v[1] in markets})
sectors = sb.multiselect("Sector", sector_opts, default=sector_opts)

ticker_opts = [t for t, v in UNIVERSE.items() if v[1] in markets and v[2] in sectors]
default_tickers = [t for t in ["AAPL", "MSFT", "NVDA", "^GSPC"] if t in ticker_opts] or ticker_opts[:4]
picked = sb.multiselect("Tickers", ticker_opts, default=default_tickers, format_func=label)

custom = sb.text_input("Add custom tickers (comma separated)", placeholder="e.g. NFLX, WIPRO.NS, DOGE-USD")
custom_list = [c.strip().upper() for c in custom.split(",") if c.strip()]
tickers = list(dict.fromkeys(picked + custom_list))

sb.subheader("2. Time")
range_mode = sb.radio("Range", ["Preset", "Custom"], horizontal=True)
today = date.today()
if range_mode == "Preset":
    preset = sb.select_slider("Period", options=list(PERIODS), value="1Y")
    start = date(today.year, 1, 1) if preset == "YTD" else today - timedelta(days=PERIODS[preset])
    end = today
else:
    date_val = sb.date_input(
        "Start / End",
        value=(today - timedelta(days=365), today),
        max_value=today,
    )
    if isinstance(date_val, (tuple, list)):
        if len(date_val) == 2:
            start, end = date_val[0], date_val[1]
        elif len(date_val) == 1:
            start = end = date_val[0]
        else:
            start, end = today - timedelta(days=365), today
    else:
        start = end = date_val

interval_name = sb.selectbox("Interval", list(INTERVALS), index=0)
interval = INTERVALS[interval_name]

with sb.expander("3. Chart & Indicators", expanded=False):
    price_field = st.selectbox("Price field", ["Close", "Open", "High", "Low"])
    chart_type = st.radio(
        "Chart type (Technicals)",
        ["Candlestick", "OHLC", "Line", "Area"],
        horizontal=True,
    )
    normalize = st.toggle("Rebase prices to 100", value=True)
    log_scale = st.toggle("Log scale", value=False)
    indicators = st.multiselect(
        "Indicators",
        INDICATORS,
        default=["SMA 20", "SMA 50", "Volume", "RSI (14)"],
    )

with sb.expander("4. Screener", expanded=False):
    ret_range = st.slider("Period return % between", -100, 500, (-100, 500), step=5)
    max_vol = st.slider("Max annualised volatility %", 5, 200, 200, step=5)
    min_sharpe = st.slider("Min Sharpe ratio", -3.0, 5.0, -3.0, step=0.1)
    apply_screen = st.checkbox("Apply screener to all charts", value=False)
    rf = st.number_input("Risk-free rate % (for Sharpe)", 0.0, 15.0, 4.0, step=0.25) / 100

if sb.button("🔄 Clear cache & refresh", width="stretch"):
    st.cache_data.clear()
    st.rerun()

# =====================================================================
# Header & Data Load
# =====================================================================
st.markdown(
    f"""<div class="mp-hero">
      <div>
        <div class="mp-kicker">Live Market Analytics</div>
        <div class="mp-title">Market Pulse Dashboard</div>
        <div class="mp-sub">Stocks, indices, ETFs, crypto &amp; FX powered by Yahoo Finance</div>
      </div>
      <div class="mp-pills">
        <span class="mp-pill">{len(tickers)} Selected</span>
        <span class="mp-pill">{interval_name} Bars</span>
        <span class="mp-pill">{start:%d %b %Y} → {end:%d %b %Y}</span>
      </div>
    </div>
    <div class="mp-mobile-tip">💡 Tap <b>›</b> at the top-left to open filters &amp; tickers.</div>""",
    unsafe_allow_html=True,
)

if not tickers:
    st.info("Pick at least one ticker in the sidebar to begin.")
    st.stop()
if start >= end:
    st.warning("Select an end date after the start date.")
    st.stop()

with st.spinner(f"Loading {len(tickers)} ticker(s) from Yahoo Finance..."):
    data = load_prices(tuple(tickers), start, end, interval)

if not data or "Close" not in data or data["Close"].empty:
    st.error(
        "Unable to load price data from Yahoo Finance right now. "
        "This can happen due to invalid ticker symbols, a narrow date range, or temporary Yahoo Finance rate limits."
    )
    if st.button("🔄 Retry download"):
        st.cache_data.clear()
        st.rerun()
    st.stop()

missing = [t for t in tickers if t not in data["Close"].columns]
if missing:
    st.warning(f"No data returned for: {', '.join(missing)}")

price_df = data.get(price_field, data["Close"]).dropna(how="all")
ppy = PERIODS_PER_YEAR[interval]
summary = an.summary_table(data["Close"], ppy, rf)

if summary.empty:
    st.warning("Not enough price bars in the selected date range to compute analytics. Widen the timeframe.")
    st.stop()

screen_mask = (
    summary["Period Return %"].fillna(-9999).between(*ret_range)
    & (summary["Volatility %"].fillna(0) <= max_vol)
    & (summary["Sharpe"].fillna(-99) >= min_sharpe)
)
passed = summary.index[screen_mask].tolist()
active = passed if apply_screen else list(summary.index)
if not active:
    st.warning("No tickers pass the screener. Relax the filters in section 4.")
    st.stop()

prices = price_df[[t for t in active if t in price_df.columns]]
color_map = {t: PALETTE[i % len(PALETTE)] for i, t in enumerate(summary.index)}

st.caption(
    f"{len(active)} active tickers · {len(prices):,} bars · screener pass: {len(passed)}/{len(summary)}"
)

tab_over, tab_tech, tab_risk, tab_fund, tab_data = st.tabs(
    ["Overview", "Technicals", "Risk & Returns", "Fundamentals", "Data"]
)

# =====================================================================
# Overview
# =====================================================================
with tab_over:
    kpi_cards = []
    for t in active[:6]:
        row = summary.loc[t]
        ret_val = row["Period Return %"]
        tone = "up" if pd.notna(ret_val) and ret_val >= 0 else "down" if pd.notna(ret_val) else "neutral"
        chg_str = f"Last bar: {row['Change %']:+.2f}%" if pd.notna(row["Change %"]) else ""
        kpi_cards.append(
            {
                "label": label(t),
                "value": f"{row['Last Price']:,.2f}",
                "delta": f"{ret_val:+.1f}% period" if pd.notna(ret_val) else "n/a",
                "tone": tone,
                "help": chg_str,
            }
        )
    render_kpi_grid(kpi_cards)

    plot_df = an.normalize(prices) if normalize else prices
    fig = go.Figure()
    for t in plot_df.columns:
        s_plot = plot_df[t].dropna()
        fig.add_trace(
            go.Scatter(
                x=s_plot.index,
                y=s_plot.values,
                name=t,
                hovertemplate=f"{label(t)}<br>%{{x|%d %b %Y}}: %{{y:,.2f}}<extra></extra>",
                line=dict(color=color_map[t], width=2),
            )
        )
    apply_mobile_chart_layout(
        fig,
        height=400,
        title=f"{price_field} price{' (rebased to 100)' if normalize else ''}",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="top", y=-0.16, x=0, font=dict(size=11)),
        yaxis_type="log" if log_scale else "linear",
    )
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)

    c1, c2 = st.columns([3, 2])
    with c1:
        st.subheader("Screener")
        view = summary.copy()
        view.insert(0, "Name", [UNIVERSE.get(t, (t,))[0] for t in view.index])
        view.insert(1, "Pass", ["✅" if t in passed else "—" for t in view.index])
        num_cols = list(view.select_dtypes(include="number").columns)
        styler = view.style.format({c: "{:,.2f}" for c in num_cols}, na_rep="–")
        if view["Period Return %"].notna().any() and view["Period Return %"].nunique(dropna=True) > 1:
            styler = styler.background_gradient(subset=["Period Return %"], cmap="RdYlGn")
        st.dataframe(styler, width="stretch")
    with c2:
        st.subheader("Period return")
        bar = summary.loc[active, "Period Return %"].dropna().sort_values()
        if bar.empty:
            st.info("No period return values available.")
        else:
            fig = go.Figure(
                go.Bar(
                    x=bar.values,
                    y=[label(t) for t in bar.index],
                    orientation="h",
                    marker_color=[UP if v >= 0 else DOWN for v in bar.values],
                    text=[f"{v:+.1f}%" for v in bar.values],
                    textposition="outside",
                    cliponaxis=False,
                )
            )
            pad = max(abs(float(bar.min())), abs(float(bar.max())), 1.0) * 1.35
            x_min = min(float(bar.min()) * 1.35, 0.0) or -pad * 0.1
            x_max = max(float(bar.max()) * 1.35, 0.0) or pad * 0.1
            apply_mobile_chart_layout(
                fig,
                height=max(220, 56 * len(bar)),
                xaxis=dict(title="%", range=[x_min, x_max]),
            )
            fig.update_layout(margin=dict(l=8, r=42, t=12, b=10))
            st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)

# =====================================================================
# Technicals
# =====================================================================
with tab_tech:
    focus = st.selectbox("Ticker", active, format_func=label, key="tech_ticker")
    c = data["Close"][focus].dropna() if focus in data["Close"].columns else pd.Series(dtype=float)
    has_ohlc = all(
        f in data and focus in data[f].columns and data[f][focus].notna().any()
        for f in ("Open", "High", "Low")
    )
    px_series = (
        data[price_field][focus].dropna()
        if price_field in data and focus in data[price_field].columns
        else c
    )
    v = (
        data["Volume"][focus].dropna()
        if "Volume" in data and focus in data["Volume"].columns
        else pd.Series(dtype=float)
    )

    if c.empty:
        st.info("No price bars available for this ticker.")
    else:
        lower_panels = [
            i for i in ["Volume", "RSI (14)", "MACD"]
            if i in indicators and (i != "Volume" or not v.empty)
        ]
        rows = 1 + len(lower_panels)
        heights = [0.56] + [0.44 / len(lower_panels)] * len(lower_panels) if lower_panels else [1.0]
        fig = make_subplots(
            rows=rows,
            cols=1,
            shared_xaxes=True,
            vertical_spacing=0.04,
            row_heights=heights,
            subplot_titles=[label(focus)] + lower_panels,
        )

        eff_type = chart_type if (has_ohlc or chart_type in ("Line", "Area")) else "Line"
        if eff_type == "Candlestick":
            o, h, l = (data[f][focus].reindex(c.index) for f in ("Open", "High", "Low"))
            fig.add_trace(
                go.Candlestick(
                    x=c.index,
                    open=o,
                    high=h,
                    low=l,
                    close=c,
                    name="Price",
                    increasing_line_color=UP,
                    decreasing_line_color=DOWN,
                ),
                1,
                1,
            )
        elif eff_type == "OHLC":
            o, h, l = (data[f][focus].reindex(c.index) for f in ("Open", "High", "Low"))
            fig.add_trace(
                go.Ohlc(
                    x=c.index,
                    open=o,
                    high=h,
                    low=l,
                    close=c,
                    name="Price",
                    increasing_line_color=UP,
                    decreasing_line_color=DOWN,
                ),
                1,
                1,
            )
        else:
            fig.add_trace(
                go.Scatter(
                    x=px_series.index,
                    y=px_series.values,
                    name=price_field,
                    line=dict(color=PALETTE[0], width=2),
                    fill="tozeroy" if eff_type == "Area" else None,
                ),
                1,
                1,
            )

        overlays = {
            "SMA 20": (an.sma(c, 20), "#f97316"),
            "SMA 50": (an.sma(c, 50), "#7c3aed"),
            "SMA 200": (an.sma(c, 200), "#0891b2"),
            "EMA 20": (an.ema(c, 20), "#db2777"),
        }
        for name, (series, colr) in overlays.items():
            if name in indicators and series.notna().any():
                fig.add_trace(
                    go.Scatter(x=series.index, y=series.values, name=name, line=dict(color=colr, width=1.4)),
                    1,
                    1,
                )
        if "Bollinger Bands" in indicators:
            up_b, _, lo_b = an.bollinger(c)
            if up_b.notna().any():
                fig.add_trace(
                    go.Scatter(x=up_b.index, y=up_b.values, name="BB upper", line=dict(color="#9ca3af", width=1)),
                    1,
                    1,
                )
                fig.add_trace(
                    go.Scatter(
                        x=lo_b.index,
                        y=lo_b.values,
                        name="BB lower",
                        line=dict(color="#9ca3af", width=1),
                        fill="tonexty",
                        fillcolor="rgba(156,163,175,.12)",
                    ),
                    1,
                    1,
                )

        for i, panel in enumerate(lower_panels, start=2):
            if panel == "Volume":
                vol_colors = np.where(c.reindex(v.index).diff().fillna(0) >= 0, UP, DOWN)
                fig.add_trace(
                    go.Bar(x=v.index, y=v.values, name="Volume", marker_color=vol_colors, opacity=0.6),
                    i,
                    1,
                )
            elif panel == "RSI (14)":
                rsi_s = an.rsi(c)
                fig.add_trace(
                    go.Scatter(x=rsi_s.index, y=rsi_s.values, name="RSI", line=dict(color="#7c3aed")),
                    i,
                    1,
                )
                for lvl in (30, 70):
                    fig.add_hline(y=lvl, line_dash="dot", line_color="#9ca3af", row=i, col=1)
            elif panel == "MACD":
                line, sig, hist = an.macd(c)
                fig.add_trace(
                    go.Bar(
                        x=hist.index,
                        y=hist.values,
                        name="MACD hist",
                        marker_color=np.where(hist >= 0, UP, DOWN),
                        opacity=0.5,
                    ),
                    i,
                    1,
                )
                fig.add_trace(go.Scatter(x=line.index, y=line.values, name="MACD", line=dict(color=PALETTE[0])), i, 1)
                fig.add_trace(go.Scatter(x=sig.index, y=sig.values, name="Signal", line=dict(color="#f97316")), i, 1)

        apply_mobile_chart_layout(
            fig,
            height=300 + 150 * len(lower_panels),
            xaxis_rangeslider_visible=False,
            hovermode="x unified",
            legend=dict(orientation="h", yanchor="top", y=-0.08, x=0, font=dict(size=11)),
        )
        fig.update_layout(margin=dict(l=8, r=8, t=44, b=14))
        if log_scale:
            fig.update_yaxes(type="log", row=1, col=1)
        st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)

        r = summary.loc[focus]
        last_rsi = an.rsi(c).dropna()
        chg = r["Change %"]
        render_kpi_grid(
            [
                {
                    "label": "Last",
                    "value": f"{r['Last Price']:,.2f}",
                    "delta": f"{chg:+.2f}%" if pd.notna(chg) else "",
                    "tone": "up" if pd.notna(chg) and chg >= 0 else "down" if pd.notna(chg) else "neutral",
                },
                {"label": "Period high", "value": f"{r['Period High']:,.2f}"},
                {"label": "Period low", "value": f"{r['Period Low']:,.2f}"},
                {"label": "RSI (14)", "value": f"{last_rsi.iloc[-1]:.1f}" if len(last_rsi) else "n/a"},
                {"label": "Max drawdown", "value": f"{r['Max Drawdown %']:.1f}%"},
            ]
        )

# =====================================================================
# Risk & returns
# =====================================================================
with tab_risk:
    close_active = data["Close"][[t for t in active if t in data["Close"].columns]]
    rets = an.returns(close_active)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Risk vs return")
        s = summary.loc[active].reset_index()
        ann_ret_map = rets.mean() * ppy * 100
        s["Annual Return %"] = s["Ticker"].map(ann_ret_map)
        s_plot = s.dropna(subset=["Volatility %", "Annual Return %"]).copy()
        if s_plot.empty:
            st.info("Not enough data points to plot risk vs return.")
        else:
            s_plot["Bubble"] = np.clip(s_plot["Sharpe"].fillna(0) + 3, 0.5, 10.0)
            fig = px.scatter(
                s_plot,
                x="Volatility %",
                y="Annual Return %",
                text="Ticker",
                color="Ticker",
                size="Bubble",
                color_discrete_map=color_map,
                hover_data={"Sharpe": ":.2f", "Max Drawdown %": ":.2f", "Bubble": False},
            )
            fig.update_traces(textposition="top center")
            apply_mobile_chart_layout(fig, height=360, showlegend=False)
            fig.update_layout(margin=dict(l=8, r=8, t=14, b=10))
            st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)
    with c2:
        st.subheader("Correlation of returns")
        if len(active) > 1:
            corr = rets.corr().dropna(how="all").dropna(axis=1, how="all")
            if corr.empty:
                st.info("Insufficient overlapping bars to compute correlation.")
            else:
                fig = px.imshow(corr, text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1)
                apply_mobile_chart_layout(fig, height=360)
                fig.update_layout(margin=dict(l=8, r=8, t=14, b=10))
                st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)
        else:
            st.info("Select two or more tickers to see correlations.")

    st.subheader("Drawdown from running peak")
    dd = an.drawdown(close_active) * 100
    fig = go.Figure()
    for t in dd.columns:
        dd_s = dd[t].dropna()
        fig.add_trace(
            go.Scatter(
                x=dd_s.index,
                y=dd_s.values,
                name=t,
                line=dict(color=color_map[t]),
                fill="tozeroy",
                opacity=0.45,
            )
        )
    apply_mobile_chart_layout(
        fig,
        height=310,
        yaxis_title="%",
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="top", y=-0.18, x=0, font=dict(size=11)),
    )
    fig.update_layout(margin=dict(l=8, r=8, t=14, b=10))
    st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Return distribution")
        long = (rets * 100).melt(var_name="Ticker", value_name="Return %").dropna()
        if long.empty:
            st.info("No return observations to plot.")
        else:
            fig = px.histogram(
                long,
                x="Return %",
                color="Ticker",
                nbins=60,
                barmode="overlay",
                opacity=0.55,
                color_discrete_map=color_map,
            )
            apply_mobile_chart_layout(
                fig,
                height=330,
                legend=dict(orientation="h", yanchor="top", y=-0.18, x=0, font=dict(size=11)),
            )
            fig.update_layout(margin=dict(l=8, r=8, t=14, b=10))
            st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)
    with c2:
        st.subheader("Rolling annualised volatility")
        win = st.slider("Rolling volatility window (bars)", 5, 120, 30)
        rv = rets.rolling(win).std() * np.sqrt(ppy) * 100
        if rv.dropna(how="all").empty:
            st.info(f"Need at least {win} bars to compute rolling volatility.")
        else:
            fig = go.Figure()
            for t in rv.columns:
                rv_s = rv[t].dropna()
                fig.add_trace(go.Scatter(x=rv_s.index, y=rv_s.values, name=t, line=dict(color=color_map[t])))
            apply_mobile_chart_layout(
                fig,
                height=280,
                yaxis_title="%",
                hovermode="x unified",
                legend=dict(orientation="h", yanchor="top", y=-0.22, x=0, font=dict(size=11)),
            )
            fig.update_layout(margin=dict(l=8, r=8, t=14, b=10))
            st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)

    st.subheader("Monthly returns heatmap")
    hm_t = st.selectbox("Ticker", active, format_func=label, key="hm_ticker")
    monthly = resample_monthly_returns(close_active[hm_t]) if hm_t in close_active.columns else pd.Series(dtype=float)
    if len(monthly):
        tbl = monthly.to_frame("r").assign(Year=monthly.index.year, Month=monthly.index.strftime("%b"))
        pivot = tbl.pivot(index="Year", columns="Month", values="r")
        order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
        pivot = pivot[[m for m in order if m in pivot.columns]]
        if not pivot.empty:
            fig = px.imshow(
                pivot,
                text_auto=".1f",
                color_continuous_scale="RdYlGn",
                color_continuous_midpoint=0,
                aspect="auto",
            )
            apply_mobile_chart_layout(fig, height=130 + 40 * len(pivot))
            fig.update_layout(margin=dict(l=8, r=8, t=14, b=10))
            st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)
    else:
        st.info("Widen the date range to at least 2 months to view monthly returns.")

# =====================================================================
# Fundamentals
# =====================================================================
with tab_fund:
    st.caption("Snapshot from `Ticker.info`. Indices, crypto and FX have few or no fundamentals.")
    with st.spinner("Fetching company profiles..."):
        info = load_many_info(active)
    if info.empty:
        st.info("No fundamentals available for the selected tickers.")
    else:
        fmt = info.set_index("Ticker").copy()
        numeric_cols = [
            "Market Cap",
            "P/E (TTM)",
            "Forward P/E",
            "Price / Book",
            "Dividend Yield",
            "Beta",
            "Profit Margin",
            "ROE",
            "52W High",
            "52W Low",
        ]
        for col in numeric_cols:
            if col in fmt.columns:
                fmt[col] = pd.to_numeric(fmt[col], errors="coerce")
        if "Market Cap" in fmt.columns:
            fmt["Market Cap"] = fmt["Market Cap"] / 1e9
            fmt = fmt.rename(columns={"Market Cap": "Market Cap (bn)"})
        if "Dividend Yield" in fmt.columns:
            fmt = fmt.rename(columns={"Dividend Yield": "Dividend Yield %"})

        text_cols = fmt.select_dtypes(exclude="number").columns
        for col in text_cols:
            fmt[col] = fmt[col].astype("string").fillna("–")

        num_fmt_cols = list(fmt.select_dtypes(include="number").columns)
        st.dataframe(
            fmt.style.format({c: "{:,.2f}" for c in num_fmt_cols}, na_rep="–"),
            width="stretch",
        )

        num = fmt.select_dtypes("number")
        valid_metrics = [c for c in num.columns if num[c].notna().any()]
        if valid_metrics:
            metric = st.selectbox("Compare metric", valid_metrics)
            series = num[metric].dropna().sort_values(ascending=False)
            if not series.empty:
                fig = px.bar(
                    x=series.index,
                    y=series.values,
                    color=series.index,
                    color_discrete_map=color_map,
                    labels={"x": "Ticker", "y": metric},
                )
                apply_mobile_chart_layout(fig, height=340, showlegend=False)
                fig.update_layout(margin=dict(l=8, r=8, t=14, b=10))
                st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)

    st.divider()
    f_t = st.selectbox("Deep dive", active, format_func=label, key="fund_ticker")
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Income statement (annual)")
        fin = load_financials(f_t)
        if fin.empty:
            st.info("No income statement for this ticker.")
        else:
            fin_num_cols = list(fin.select_dtypes(include="number").columns)
            st.dataframe(fin.style.format({c: "{:,.0f}" for c in fin_num_cols}, na_rep="–"), width="stretch")
            plot_rows = [r for r in ["Total Revenue", "Net Income"] if r in fin.index]
            if plot_rows:
                plot = fin.loc[plot_rows].T.sort_index() / 1e9
                if not plot.dropna(how="all").empty:
                    fig = go.Figure(
                        [
                            go.Bar(
                                x=plot.index.astype(str),
                                y=plot[col],
                                name=col,
                                marker_color=PALETTE[i],
                            )
                            for i, col in enumerate(plot.columns)
                        ]
                    )
                    apply_mobile_chart_layout(
                        fig,
                        height=300,
                        barmode="group",
                        yaxis_title="Billions",
                        legend=dict(orientation="h", yanchor="top", y=-0.18, x=0, font=dict(size=11)),
                    )
                    fig.update_layout(margin=dict(l=8, r=8, t=14, b=10))
                    st.plotly_chart(fig, width="stretch", config=PLOTLY_CFG)
    with c2:
        st.subheader("Dividend history")
        div = load_dividends(f_t)
        if not div.empty and isinstance(div.index, pd.DatetimeIndex):
            div = div[div.index >= pd.Timestamp(start) - pd.DateOffset(years=5)]
        if div.empty:
            st.info("No dividends recorded.")
        else:
            st.bar_chart(div.rename("Dividend"))

# =====================================================================
# Data
# =====================================================================
with tab_data:
    avail_fields = [f for f in ["Close", "Open", "High", "Low", "Volume"] if f in data and not data[f].empty]
    if not avail_fields:
        st.info("No OHLCV table data available.")
    else:
        field = st.radio("Field", avail_fields, horizontal=True)
        cols_ok = [t for t in active if t in data[field].columns]
        table = data[field][cols_ok].sort_index(ascending=False)
        table = table.round(0 if field == "Volume" else 2)
        if isinstance(table.index, pd.DatetimeIndex):
            table.index = table.index.date
        st.dataframe(table, width="stretch", height=420)
        d1, d2 = st.columns(2)
        d1.download_button(
            "⬇️ Download prices (CSV)",
            table.to_csv().encode(),
            file_name=f"{field.lower()}_{start}_{end}.csv",
            mime="text/csv",
            width="stretch",
        )
        d2.download_button(
            "⬇️ Download screener (CSV)",
            summary.to_csv().encode(),
            file_name="screener.csv",
            mime="text/csv",
            width="stretch",
        )

# =====================================================================
# Footer
# =====================================================================
st.markdown(
    f"""<div class="mp-foot">© {date.today().year} Market Pulse ·
    Data from Yahoo Finance via yfinance, for research and educational purposes only, not investment advice.</div>""",
    unsafe_allow_html=True,
)
