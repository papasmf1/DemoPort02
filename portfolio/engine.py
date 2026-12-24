"""Portfolio simulation and performance metrics (pandas / numpy only)."""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import BENCHMARK, INITIAL_CAPITAL_KRW, SCENARIOS
from .data import build_price_table

TRADING_DAYS = 252


@dataclass
class Result:
    id: str
    name: str
    group: str
    value: pd.Series                  # portfolio value (KRW) per trading day
    metrics: dict = field(default_factory=dict)
    annual: pd.Series = field(default_factory=pd.Series)  # calendar-year returns


def rebalance_dates(index: pd.DatetimeIndex, freq: str) -> list:
    """First trading day of each period (after the first day) for the given frequency."""
    if freq == "none":
        return []
    s = pd.Series(index, index=index)
    if freq == "monthly":
        key = s.dt.to_period("M")
    elif freq == "quarterly":
        key = s.dt.to_period("Q")
    elif freq == "annual":
        key = s.dt.to_period("Y")
    else:
        raise ValueError(f"unknown rebalance frequency: {freq}")
    firsts = s.groupby(key).first().tolist()
    return [d for d in firsts if d != index[0]]


def simulate(prices: pd.DataFrame, weights: dict, rebalance: str = "none",
             capital: float = INITIAL_CAPITAL_KRW) -> pd.Series:
    """Daily portfolio value. weights are percentages (sum ~ 100); prices are levels per holding.

    Holdings are bought at the first day's close. With rebalancing, the whole portfolio value is
    reset to the target weights at the close of each rebalance date (no transaction costs or taxes).
    """
    cols = list(weights)
    w = np.array([weights[c] for c in cols], dtype=float) / 100.0
    if not np.isclose(w.sum(), 1.0, atol=1e-6):
        raise ValueError(f"weights must sum to 100 (got {w.sum() * 100:.4f})")
    P = prices[cols].to_numpy(dtype=float)
    idx = prices.index
    reb = set(rebalance_dates(idx, rebalance))

    values = np.empty(len(idx))
    units = capital * w / P[0]
    values[0] = capital
    for t in range(1, len(idx)):
        if idx[t] in reb:
            v = float(P[t] @ units)      # rebalance at today's close
            units = v * w / P[t]
        values[t] = float(P[t] @ units)
    return pd.Series(values, index=idx, name="value")


def metrics_for(value: pd.Series) -> dict:
    """Headline metrics for a daily value series (risk-free rate assumed 0)."""
    ret = value.pct_change().dropna()
    years = (value.index[-1] - value.index[0]).days / 365.25
    total = value.iloc[-1] / value.iloc[0] - 1
    cagr = (value.iloc[-1] / value.iloc[0]) ** (1 / years) - 1 if years > 0 else np.nan
    vol = ret.std(ddof=1) * np.sqrt(TRADING_DAYS)
    sharpe = ret.mean() / ret.std(ddof=1) * np.sqrt(TRADING_DAYS) if ret.std(ddof=1) > 0 else np.nan
    dd = value / value.cummax() - 1
    mdd = dd.min()
    annual = annual_returns(value)
    return {
        "시작일": value.index[0].date().isoformat(),
        "종료일": value.index[-1].date().isoformat(),
        "기간(년)": years,
        "최종 자산(원)": value.iloc[-1],
        "총수익률": total,
        "CAGR": cagr,
        "연간 변동성": vol,
        "샤프지수": sharpe,
        "최대낙폭(MDD)": mdd,
        "칼마비율": cagr / abs(mdd) if mdd < 0 else np.nan,
        "최고 연도": annual.max() if len(annual) else np.nan,
        "최악 연도": annual.min() if len(annual) else np.nan,
    }


def annual_returns(value: pd.Series) -> pd.Series:
    """Calendar-year returns; the first year starts from the first day's value."""
    year_end = value.groupby(value.index.year).last()
    base = pd.concat([pd.Series([value.iloc[0]], index=[value.index[0].year - 1]), year_end])
    out = base.pct_change().dropna()
    out.index = out.index.astype(int)
    return out


def run_scenarios(scenarios=None, capital: float = INITIAL_CAPITAL_KRW,
                  start: str | None = None, end: str | None = None,
                  include_benchmark: bool = True) -> dict:
    """Run the given scenarios (default: all) plus the SPY benchmark. Returns {id: Result}."""
    from .config import END_DATE, START_DATE
    scenarios = scenarios or SCENARIOS
    start = start or START_DATE
    end = end or END_DATE
    all_tickers = set()
    for sc in scenarios:
        all_tickers |= set(sc["weights"])
    all_tickers.add(BENCHMARK)
    prices = build_price_table(all_tickers, start=start, end=end)

    results = {}
    for sc in scenarios:
        v = simulate(prices, sc["weights"], sc["rebalance"], capital)
        results[sc["id"]] = Result(sc["id"], sc["name"], sc["group"], v, metrics_for(v), annual_returns(v))
    if include_benchmark:
        v = simulate(prices, {BENCHMARK: 100}, "none", capital)
        results["BM"] = Result("BM", "벤치마크 SPY 보유", "벤치마크", v, metrics_for(v), annual_returns(v))
    return results


def summary_table(results: dict) -> pd.DataFrame:
    rows = {}
    for rid, r in results.items():
        rows[f"{rid} {r.name}"] = r.metrics
    df = pd.DataFrame(rows).T
    return df


def annual_table(results: dict) -> pd.DataFrame:
    return pd.DataFrame({f"{r.id} {r.name}": r.annual for r in results.values()}).T
