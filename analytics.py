"""Technical indicators and performance / risk metrics."""

import numpy as np
import pandas as pd


# ---------- indicators (operate on a single price Series) ----------

def sma(s: pd.Series, n: int) -> pd.Series:
    return s.rolling(n).mean()


def ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False).mean()


def bollinger(s: pd.Series, n: int = 20, k: float = 2.0):
    mid = sma(s, n)
    sd = s.rolling(n).std()
    return mid + k * sd, mid, mid - k * sd


def rsi(s: pd.Series, n: int = 14) -> pd.Series:
    delta = s.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    return 100 - 100 / (1 + rs)


def macd(s: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9):
    line = ema(s, fast) - ema(s, slow)
    sig = ema(line, signal)
    return line, sig, line - sig


# ---------- performance metrics (operate on a price DataFrame) ----------

def returns(prices: pd.DataFrame) -> pd.DataFrame:
    """Bar-over-bar returns per ticker on its own trading calendar."""
    if prices.empty:
        return prices.copy()
    cols = {c: prices[c].dropna().pct_change() for c in prices.columns}
    return pd.DataFrame(cols, index=prices.index).dropna(how="all")


def normalize(prices: pd.DataFrame, base: float = 100.0) -> pd.DataFrame:
    if prices.empty:
        return prices.copy()
    first_valid = prices.apply(lambda s: s.dropna().iloc[0] if s.notna().any() else np.nan)
    return prices.div(first_valid.replace(0, np.nan)).mul(base)


def drawdown(prices: pd.DataFrame) -> pd.DataFrame:
    if prices.empty:
        return prices.copy()
    cols = {}
    for c in prices.columns:
        s = prices[c].dropna()
        cols[c] = s / s.cummax() - 1 if not s.empty else s
    return pd.DataFrame(cols, index=prices.index)


def summary_table(prices: pd.DataFrame, periods_per_year: int, rf: float = 0.0) -> pd.DataFrame:
    """One row per ticker with return, volatility, Sharpe, drawdown etc."""
    rows = []
    for t in prices.columns:
        p = prices[t].dropna()
        if len(p) < 2:
            continue
        r = p.pct_change().dropna()
        if r.empty:
            continue
        years = max((p.index[-1] - p.index[0]).days / 365.25, 1e-9)
        total = (p.iloc[-1] / p.iloc[0] - 1) if p.iloc[0] else np.nan
        cagr = (1 + total) ** (1 / years) - 1 if (years >= 0.9 and pd.notna(total) and total > -1) else np.nan
        vol = float(r.std()) * np.sqrt(periods_per_year) if len(r) > 1 else np.nan
        ann_ret = float(r.mean()) * periods_per_year
        sharpe = (ann_ret - rf) / vol if (pd.notna(vol) and vol > 0) else np.nan
        neg = r[r < 0]
        downside = float(neg.std()) * np.sqrt(periods_per_year) if len(neg) > 1 else np.nan
        sortino = (ann_ret - rf) / downside if (pd.notna(downside) and downside > 0) else np.nan
        dd_min = float((p / p.cummax() - 1).min()) * 100
        rows.append({
            "Ticker": t,
            "Last Price": float(p.iloc[-1]),
            "Change %": float(p.iloc[-1] / p.iloc[-2] - 1) * 100 if p.iloc[-2] else np.nan,
            "Period Return %": float(total) * 100 if pd.notna(total) else np.nan,
            "CAGR %": float(cagr) * 100 if pd.notna(cagr) else np.nan,
            "Volatility %": float(vol) * 100 if pd.notna(vol) else np.nan,
            "Sharpe": float(sharpe) if pd.notna(sharpe) else np.nan,
            "Sortino": float(sortino) if pd.notna(sortino) else np.nan,
            "Max Drawdown %": dd_min,
            "Best Period %": float(r.max()) * 100,
            "Worst Period %": float(r.min()) * 100,
            "Period High": float(p.max()),
            "Period Low": float(p.min()),
        })
    return pd.DataFrame(rows).set_index("Ticker") if rows else pd.DataFrame()
