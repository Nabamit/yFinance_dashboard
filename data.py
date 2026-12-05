"""Data access layer: every call to yfinance goes through here and is cached."""

from datetime import date, timedelta
from typing import Dict, List

import pandas as pd
import streamlit as st
import yfinance as yf

from config import FUNDAMENTAL_FIELDS

FIELDS = ["Open", "High", "Low", "Close", "Volume"]


class _DownloadError(Exception):
    """Raised on transient download errors so Streamlit does not cache failures."""


def _clean_index(idx: pd.Index, normalize_dates: bool = True) -> pd.DatetimeIndex:
    dt_idx = pd.to_datetime(idx, errors="coerce")
    if getattr(dt_idx, "tz", None) is not None:
        dt_idx = dt_idx.tz_localize(None)
    if normalize_dates:
        dt_idx = dt_idx.normalize()
    return dt_idx


def _extract_ohlcv(raw: pd.DataFrame, tickers: tuple, normalize_dates: bool) -> Dict[str, pd.DataFrame]:
    if raw is None or raw.empty:
        return {}

    if not isinstance(raw.columns, pd.MultiIndex):
        raw = raw.copy()
        raw.columns = pd.MultiIndex.from_product([raw.columns, [tickers[0]]])
    elif raw.columns.nlevels == 2:
        lvl0 = set(raw.columns.get_level_values(0))
        if not any(f in lvl0 for f in FIELDS):
            # Fallback if yfinance returned (Ticker, Field) instead of (Field, Ticker)
            raw = raw.swaplevel(0, 1, axis=1)

    out: Dict[str, pd.DataFrame] = {}
    for f in FIELDS:
        if f in raw.columns.get_level_values(0):
            sub = raw[f]
            df = sub.to_frame(name=tickers[0]) if isinstance(sub, pd.Series) else sub.copy()
            df.index = _clean_index(df.index, normalize_dates=normalize_dates)
            df = df[~df.index.isna()]
            df = df.apply(pd.to_numeric, errors="coerce")
            df = df.groupby(level=0).last().sort_index()
            df = df.dropna(how="all")
            if not df.empty:
                out[f] = df

    if "Close" in out:
        valid = [t for t in out["Close"].columns if out["Close"][t].notna().any()]
        out = {f: d[[c for c in valid if c in d.columns]] for f, d in out.items()}
    return out


@st.cache_data(ttl=3600, show_spinner=False)
def _load_prices_cached(tickers: tuple, start: date, end: date, interval: str) -> Dict[str, pd.DataFrame]:
    normalize_dates = interval in ("1d", "1wk", "1mo")
    try:
        raw = yf.download(
            list(tickers),
            start=start,
            end=end + timedelta(days=1),  # yfinance end date is exclusive
            interval=interval,
            auto_adjust=True,
            progress=False,
            group_by="column",
            threads=False,
        )
        out = _extract_ohlcv(raw, tickers, normalize_dates)
        if out and "Close" in out and not out["Close"].empty:
            return out
    except Exception:
        pass

    # Fallback: fetch tickers individually so one bad symbol or batch error does not break all
    per_ticker: Dict[str, Dict[str, pd.Series]] = {f: {} for f in FIELDS}
    any_data = False
    for t in tickers:
        try:
            hist = yf.Ticker(t).history(
                start=start,
                end=end + timedelta(days=1),
                interval=interval,
                auto_adjust=True,
            )
            if hist is None or hist.empty:
                continue
            hist.index = _clean_index(hist.index, normalize_dates=normalize_dates)
            hist = hist[~hist.index.isna()].groupby(level=0).last().sort_index()
            for f in FIELDS:
                if f in hist.columns:
                    s = pd.to_numeric(hist[f], errors="coerce").dropna()
                    if not s.empty:
                        per_ticker[f][t] = s
                        any_data = True
        except Exception:
            continue

    if not any_data:
        raise _DownloadError("No price data returned from Yahoo Finance.")

    out: Dict[str, pd.DataFrame] = {}
    for f in FIELDS:
        if per_ticker[f]:
            df = pd.DataFrame(per_ticker[f]).sort_index().dropna(how="all")
            if not df.empty:
                out[f] = df
    if "Close" not in out or out["Close"].empty:
        raise _DownloadError("No close price data returned from Yahoo Finance.")
    return out


def load_prices(tickers: tuple, start: date, end: date, interval: str) -> Dict[str, pd.DataFrame]:
    """Download OHLCV history and return {field: DataFrame[date x ticker]}."""
    if not tickers:
        return {}
    try:
        return _load_prices_cached(tickers, start, end, interval)
    except _DownloadError:
        return {}
    except Exception:
        return {}


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def load_info(ticker: str) -> dict:
    """Fundamental snapshot for one ticker (empty dict if unavailable)."""
    try:
        info = yf.Ticker(ticker).info or {}
    except Exception:
        return {}
    snap = {label: info.get(key) for key, label in FUNDAMENTAL_FIELDS.items()}
    if not any(v is not None for v in snap.values()):
        return {}
    return snap


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def load_dividends(ticker: str) -> pd.Series:
    try:
        s = yf.Ticker(ticker).dividends
        if s is None or s.empty:
            return pd.Series(dtype=float, index=pd.DatetimeIndex([]))
        s = pd.to_numeric(s, errors="coerce").dropna()
        s.index = _clean_index(s.index, normalize_dates=True)
        s = s[~s.index.isna()].sort_index()
        return s
    except Exception:
        return pd.Series(dtype=float, index=pd.DatetimeIndex([]))


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def load_financials(ticker: str) -> pd.DataFrame:
    """Annual income statement (rows = line items, columns = fiscal years)."""
    try:
        df = yf.Ticker(ticker).income_stmt
        if df is None or df.empty:
            return pd.DataFrame()
        df = df.copy()
        df.columns = [c.year if hasattr(c, "year") else str(c) for c in df.columns]
        keep = [
            r for r in [
                "Total Revenue",
                "Gross Profit",
                "Operating Income",
                "Net Income",
                "EBITDA",
                "Diluted EPS",
            ]
            if r in df.index
        ]
        if not keep:
            return pd.DataFrame()
        sub = df.loc[keep].apply(pd.to_numeric, errors="coerce")
        return sub.dropna(how="all").dropna(axis=1, how="all")
    except Exception:
        return pd.DataFrame()


def load_many_info(tickers: List[str]) -> pd.DataFrame:
    rows = []
    for t in tickers:
        info = load_info(t)
        if info:
            rows.append({"Ticker": t, **info})
    return pd.DataFrame(rows)
