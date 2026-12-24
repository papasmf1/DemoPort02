"""Load adjusted-close prices from data/*.csv and build one aligned price table."""
from pathlib import Path

import pandas as pd

from .config import CASH_RETURN, END_DATE, HOLDING_TICKERS, PROXIES, START_DATE

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"


def load_adj_close(ticker: str) -> pd.Series:
    """Adjusted close for one ticker, indexed by date."""
    path = DATA_DIR / f"{ticker}.csv"
    if not path.exists():
        raise FileNotFoundError(f"데이터 파일 없음: {path}")
    df = pd.read_csv(path, parse_dates=["Date"])
    s = df.set_index("Date")["AdjClose"].astype(float).dropna()
    s = s[s > 0].sort_index()
    return s[~s.index.duplicated(keep="last")]


def daily_returns(ticker: str, cache: dict) -> pd.Series:
    """Daily returns for a data ticker. Before its inception, the proxy's returns are used."""
    if ticker in cache:
        return cache[ticker]
    if ticker in PROXIES and PROXIES[ticker][1] is None:
        result = daily_returns(PROXIES[ticker][0], cache)  # no own data: proxy for the whole period
    elif ticker in PROXIES:
        proxy_ticker, until = PROXIES[ticker]
        own = load_adj_close(ticker).pct_change().dropna()
        proxy = daily_returns(proxy_ticker, cache)
        cutoff = pd.Timestamp(until)
        result = pd.concat([proxy[proxy.index < cutoff], own[own.index >= cutoff]]).sort_index()
    else:
        result = load_adj_close(ticker).pct_change().dropna()
    cache[ticker] = result
    return result


def build_price_table(tickers, start=START_DATE, end=END_DATE) -> pd.DataFrame:
    """Price levels on the SPY trading calendar in [start, end], rebased to 1.0 on the first day.

    Each holding's level is chained from its (spliced) daily returns, then forward-filled
    onto the calendar. CASH grows at CASH_RETURN per year.
    """
    cache: dict = {}
    calendar = load_adj_close("SPY").loc[start:end].index
    cols = {}
    for t in sorted(set(tickers)):
        if t == "CASH":
            continue
        data_ticker = HOLDING_TICKERS.get(t, t)
        r = daily_returns(data_ticker, cache).loc[:end]
        lvl = (1 + r).cumprod()
        cols[t] = lvl.reindex(lvl.index.union(calendar)).ffill().reindex(calendar)
    table = pd.DataFrame(cols).reindex(calendar)
    table = table.dropna(how="any")  # days where every holding has a price
    if table.index[0] > calendar[0] + pd.Timedelta(days=10):
        import warnings
        warnings.warn(f"backtest starts {table.index[0].date()} (requested {calendar[0].date()}): "
                      "some holding has no data at the start date")
    if "CASH" in tickers:
        days = (table.index.to_series().diff().dt.days.fillna(0)).cumsum()
        table["CASH"] = (1 + CASH_RETURN) ** (days / 365.25)
    return table / table.iloc[0]
