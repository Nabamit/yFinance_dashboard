# Market Pulse

An interactive, mobile-responsive market analytics dashboard built with Streamlit, Plotly, and [`yfinance`](https://pypi.org/project/yfinance/) for exploring equities, indices, ETFs, crypto, commodities, and FX.

## Setup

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

## Project Structure

| File | Purpose |
|------|---------|
| `app.py` | Responsive Streamlit UI, sidebar filters, and five interactive tabs |
| `data.py` | Cached `yfinance` data access (`download`, `Ticker.info`, `income_stmt`, `dividends`) with fallback & error handling |
| `analytics.py` | Technical indicators (SMA, EMA, Bollinger Bands, RSI, MACD) and risk/return metrics |
| `config.py` | Ticker universe (US, India NSE, indices, ETFs, crypto, commodities/FX), periods, and intervals |
| `requirements.txt` | Python dependencies |
| `.streamlit/config.toml` | Streamlit theme and server settings |

## Features

- **Filters**: Market, sector, preset & custom Yahoo tickers, preset or custom date ranges, daily/weekly/monthly bars, chart overlays/indicators, and quantitative screener thresholds.
- **Overview**: Responsive KPI cards, normalized/raw price comparison chart, screener table, and period return ranking.
- **Technicals**: Candlestick, OHLC, Line, or Area charts with SMA/EMA/Bollinger overlays and Volume/RSI/MACD sub-panels.
- **Risk & Returns**: Risk-return scatter, correlation matrix, drawdown curve, return histogram, rolling volatility, and monthly return heatmap.
- **Fundamentals**: Valuation snapshot, metric comparison, annual income statement, and dividend history.
- **Data**: Filterable OHLCV table with CSV exports.

> Data is sourced from Yahoo Finance public endpoints for research and educational purposes only, not investment advice.
