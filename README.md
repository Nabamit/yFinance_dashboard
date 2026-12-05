# Market Pulse

[![Live App](https://img.shields.io/badge/Streamlit-Live%20Dashboard-FF4B4B?logo=streamlit&logoColor=white)](https://yfinancedashboard-yahooo.streamlit.app/)

**Live Dashboard:** [Market Pulse · Streamlit](https://yfinancedashboard-yahooo.streamlit.app/)

An interactive, mobile-responsive market analytics dashboard built with **Streamlit**, **Plotly**, **Pandas**, and [`yfinance`](https://pypi.org/project/yfinance/) for analyzing US & Indian (NSE) equities, market indices, ETFs, cryptocurrencies, commodities, and FX pairs.

---

## What Was Updated

1. **Clean, Brand-Free Experience**: Removed all third-party branding, logos, contact cards, and generated PDF handouts.
2. **Minimalist Header**: Streamlined top header (`Market Pulse Dashboard`) with a concise summary line showing active ticker count, date window, bar interval, row count, and screener pass ratio.
3. **Streamlit Cloud & Pandas 3.x Reliability Fixes**:
   - Replaced `dtype != object` table formatting with `select_dtypes(include="number")` for Pandas 3 `StringDtype` compatibility and guarded `background_gradient` against single-row or all-`NaN` slices.
   - Fixed `TypeError` when comparing empty dividend series (`RangeIndex`) against `pd.Timestamp` by enforcing `DatetimeIndex` returns and type guards.
   - Hardened `data.py` against Yahoo Finance rate limits, mixed MultiIndex/flat column layouts, and timezone-aware indices, with a per-ticker `yf.Ticker.history()` fallback and non-cached transient errors (`_DownloadError`).
   - Updated `analytics.py` (`returns`, `normalize`, `drawdown`, `summary_table`) to compute per-ticker returns on each instrument's own trading calendar, avoiding `NaN` propagation across US/India/Crypto holidays.
   - Added guards for 1-date custom `st.date_input` selections, missing OHLC/Volume series, empty fundamentals, and Pandas `< 2.2` / `>= 2.2` monthly resampling (`"ME"` / `"M"`).
4. **Responsive Mobile-Friendly UI**:
   - Added CSS media queries (`@media (max-width: 768px)`) for compact mobile padding and `16px` input sizing.
   - Built a CSS Grid KPI card layout (`2` columns on mobile, auto-fitting `4–6` columns on desktop).
   - Enabled horizontally scrollable touch-friendly `st.tabs`, wrapping radio groups, collapsible sidebar expanders for Chart & Screener controls, and touch-scroll-safe Plotly layouts (`scrollZoom: False`, `dragmode=False`).

---

## Data Sources & Storage (Databases)

Market Pulse is a **stateless, live-query analytics app** — it does **not** use a traditional SQL or NoSQL database (such as PostgreSQL, MySQL, or MongoDB). Instead, persistence and state are handled in three lightweight layers:

| Layer | Technology / Source | Purpose & Retention |
|---|---|---|
| **External Market Data Source** | Yahoo Finance public endpoints via `yfinance` | Live & historical OHLCV prices (`yf.download` / `Ticker.history`), company snapshots (`Ticker.info`), annual income statements (`Ticker.income_stmt`), and dividend history (`Ticker.dividends`) |
| **In-Memory Cache** | Streamlit `@st.cache_data` | Caches OHLCV price DataFrames for **1 hour** (`ttl=3600`) and fundamentals, dividends, and income statements for **6 hours** (`ttl=21600`); transient download failures are not cached so retries work immediately |
| **Static Configuration** | `config.py` | In-code ticker universe (`UNIVERSE` across 6 markets), period presets (`PERIODS`), intervals (`INTERVALS`), indicators (`INDICATORS`), and fundamental field mappings |
| **Client Exports** | CSV download buttons | On-demand browser downloads of filtered OHLCV tables and screener metrics |

---

## Overall Architecture

The application follows a clean four-module architecture:

| Module | Responsibility |
|---|---|
| `config.py` | Defines the preset ticker universe (`UNIVERSE`), markets/sectors, timeframes, intervals, annualisation factors (`PERIODS_PER_YEAR`), and indicator/fundamental mappings |
| `data.py` | Data access & caching layer (`load_prices`, `load_info`, `load_many_info`, `load_dividends`, `load_financials`); normalizes timestamps, strips timezones, enforces numeric types, and handles batch-to-individual fallbacks |
| `analytics.py` | Quantitative engine computing technical indicators (`sma`, `ema`, `bollinger`, `rsi`, `macd`) and portfolio/risk metrics (`returns`, `normalize`, `drawdown`, `summary_table`) |
| `app.py` | Streamlit presentation layer: responsive CSS, sidebar filters, KPI grid (`render_kpi_grid`), Plotly visualizations, Pandas `Styler` tables, and five interactive tabs |

---

## Data Workflow & Dashboard Flowchart

1. **User Selection (`app.py` Sidebar)**: The user selects markets, sectors, preset or custom Yahoo tickers, a preset or custom date range, bar interval (`1d` / `1wk` / `1mo`), chart options, and screener thresholds.
2. **Cached Data Ingestion (`data.py`)**: `load_prices` checks Streamlit's 1-hour `@st.cache_data` cache. On a miss, `_load_prices_cached` runs a batch `yf.download(..., auto_adjust=True)`. If batch download fails or returns empty, it falls back to individual `yf.Ticker(t).history()` calls, cleans indices, aligns dates, and converts values to numeric `DataFrame`s.
3. **Analytics & Screening (`analytics.py`)**: `summary_table` computes period return, CAGR, annualised volatility, Sharpe, Sortino, and max drawdown per ticker. The screener mask filters active tickers when **Apply screener to all charts** is enabled.
4. **Visualization (`app.py` Tabs)**:
   - **Overview**: Responsive KPI cards, normalized/raw comparison chart, screener table, and period return ranking bar chart.
   - **Technicals**: Candlestick, OHLC, Line, or Area chart with SMA/EMA/Bollinger overlays plus optional Volume, RSI (14), and MACD panels.
   - **Risk & Returns**: Risk-return scatter, correlation matrix heatmap, running-peak drawdown, return distribution histogram, rolling volatility, and monthly return calendar heatmap.
   - **Fundamentals**: On-demand (`6h` cached) `Ticker.info` snapshot, metric comparison bar chart, annual income statement, and dividend history.
   - **Data**: Filterable OHLCV table with CSV downloads for prices and screener results.

```mermaid
flowchart TD
    U["User / Mobile or Desktop Browser"] --> SB["Sidebar Filters (app.py)<br/>Universe, Dates, Interval, Chart, Screener"]
    SB --> CACHE{"@st.cache_data Hit?<br/>(1h prices / 6h fundamentals)"}

    CACHE -- "Yes" --> CLEAN["Normalized OHLCV DataFrames<br/>(Date x Ticker)"]
    CACHE -- "No" --> YFD["Batch yf.download(tickers)<br/>via yfinance"]
    YFD -- "Success" --> NORM["Normalize Index, Strip TZ,<br/>Numeric Coercion (data.py)"]
    YFD -- "Error / Empty" --> FALLBACK["Per-Ticker Fallback<br/>yf.Ticker(t).history()"]
    FALLBACK -- "Data Found" --> NORM
    FALLBACK -- "No Data" --> ERR["Show Error Banner + Retry Button<br/>(Failure Not Cached)"]
    NORM --> CLEAN

    CLEAN --> AN["Analytics Engine (analytics.py)<br/>summary_table, returns, normalize, drawdown"]
    AN --> SCR["Screener Filter Mask<br/>Return %, Max Volatility %, Min Sharpe"]
    SCR --> TABS["5 Responsive Streamlit Tabs"]

    TABS --> T1["Overview<br/>KPI Grid, Comparison Chart, Screener Table"]
    TABS --> T2["Technicals<br/>Candlestick/OHLC + SMA/EMA/BB/Volume/RSI/MACD"]
    TABS --> T3["Risk & Returns<br/>Scatter, Correlation, Drawdown, Histogram, Heatmap"]
    TABS --> T4["Fundamentals<br/>load_many_info, Income Statement, Dividends"]
    TABS --> T5["Data<br/>OHLCV Table + CSV Export"]
```

---

## Local Setup

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

---

> Data is sourced from Yahoo Finance public endpoints via `yfinance` for research and educational purposes only, not investment advice.
