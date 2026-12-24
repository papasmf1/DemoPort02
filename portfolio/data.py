"""Load adjusted-close prices from data/*.csv, apply pre-inception proxies, align to one calendar."""
from pathlib import Path

import pandas as pd

from .config import CASH_RETURN, PROXIES

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
CALENDAR_TICKER = "SPY"


def load_adj_close(name: str) -> pd.Series:
    """Adjusted close (or index level / yield / futures price) for one data file, by date."""
    path = DATA_DIR / f"{name}.csv"
    if not path.exists():
        raise FileNotFoundError(f"데이터 파일 없음: {path}")
    df = pd.read_csv(path, parse_dates=["Date"])
    s = df.set_index("Date")["AdjClose"].astype(float).dropna()
    s = s[s > 0].sort_index()
    return s[~s.index.duplicated(keep="last")]


def _source_returns(source: str, cache: dict) -> pd.Series:
    """Daily returns of a proxy source: a ticker, 'BOND:<duration>' or 'LEV2:<ticker>'."""
    if source.startswith("BOND:"):
        # Synthetic Treasury: carry = y/252, price move = -duration * change in 10y yield.
        duration = float(source.split(":", 1)[1])
        y = load_adj_close("TNX") / 100.0  # ^TNX is a yield in percent
        ret = y.shift(1) / 252 - duration * y.diff()
        return ret.dropna()
    if source.startswith("LEV2:"):
        return 2 * daily_returns(source.split(":", 1)[1], cache)
    return daily_returns(source, cache)


def daily_returns(ticker: str, cache: dict) -> pd.Series:
    """Daily returns of a ticker; before its inception the proxy's returns are used."""
    if ticker in cache:
        return cache[ticker]
    if ticker in PROXIES:
        source, until = PROXIES[ticker]
        if until is None:
            result = _source_returns(source, cache)
        else:
            own = load_adj_close(ticker).pct_change().dropna()
            proxy = _source_returns(source, cache)
            cutoff = pd.Timestamp(until)
            result = pd.concat([proxy[proxy.index < cutoff], own[own.index >= cutoff]]).sort_index()
    else:
        result = load_adj_close(ticker).pct_change().dropna()
    cache[ticker] = result
    return result


def build_price_table(tickers, start, end, cash_return=CASH_RETURN, cache=None) -> pd.DataFrame:
    """Price levels on the SPY trading calendar in [start, end], rebased to 1.0 on the first row.

    Rows are kept only where every holding has a price, so the first row may be later than
    `start` when a holding has no data (or proxy) that early. Check the table's first index.
    """
    cache = {} if cache is None else cache
    calendar = load_adj_close(CALENDAR_TICKER).loc[start:end].index
    cols = {}
    for t in sorted(set(tickers)):
        if t == "CASH":
            continue
        r = daily_returns(t, cache).loc[:end]
        lvl = (1 + r).cumprod()
        cols[t] = lvl.reindex(lvl.index.union(calendar)).ffill().reindex(calendar)
    table = pd.DataFrame(cols, index=calendar).dropna(how="any")
    if "CASH" in tickers:
        days = table.index.to_series().diff().dt.days.fillna(0).cumsum()
        table["CASH"] = (1 + cash_return) ** (days / 365.25)
    return table / table.iloc[0]
