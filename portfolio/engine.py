"""Portfolio simulation and performance metrics (pandas / numpy only)."""
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from datetime import date

from .config import BENCHMARK, END_DATE, INITIAL_CAPITAL_KRW, PROXIES, SCENARIOS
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
    status: str = "ok"                # "ok", or the reason the scenario could not run
    proxies: list = field(default_factory=list)  # holdings using a pre-inception proxy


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


def horizon_start(years: int, end: str = END_DATE) -> str:
    """Calendar start date for an N-year horizon ending at `end`."""
    e = date.fromisoformat(end)
    try:
        s = e.replace(year=e.year - years)
    except ValueError:  # Feb 29
        s = e.replace(year=e.year - years, day=28)
    return s.isoformat()


def proxies_in_use(tickers, start: str) -> list:
    """Holdings whose returns at `start` come (partly) from a proxy."""
    out = []
    t0 = pd.Timestamp(start)
    for t in sorted(tickers):
        if t in PROXIES:
            source, until = PROXIES[t]
            if until is None or pd.Timestamp(until) > t0:
                out.append(f"{t} <- {source}")
    return out


def run_scenarios(scenarios=None, capital: float = INITIAL_CAPITAL_KRW,
                  start: str = None, end: str = END_DATE, years: int = None,
                  include_benchmark: bool = True, tolerance_days: int = 7) -> dict:
    """Run scenarios over [start, end] (or `years` back from end). Returns {id: Result}.

    A scenario is marked status != "ok" when its holdings do not all have data (or proxies)
    at the start date; such a scenario has no value series.
    """
    scenarios = scenarios if scenarios is not None else SCENARIOS
    if start is None:
        if years is None:
            raise ValueError("give start or years")
        start = horizon_start(years, end)
    cache: dict = {}
    results = {}

    def _run(sc_id, name, group, weights, rebalance):
        tickers = set(weights) | {BENCHMARK}
        table = build_price_table(tickers, start, end, cache=cache)
        proxies = proxies_in_use(weights, start)
        if table.empty or (pd.Timestamp(table.index[0]) - pd.Timestamp(start)).days > tolerance_days:
            first = table.index[0].date().isoformat() if not table.empty else "없음"
            return Result(sc_id, name, group, None, status=f"데이터 부족 (첫 거래일 {first})", proxies=proxies)
        v = simulate(table, weights, rebalance, capital)
        return Result(sc_id, name, group, v, metrics_for(v), annual_returns(v), "ok", proxies)

    for sc in scenarios:
        results[sc["id"]] = _run(sc["id"], sc["name"], sc["group"], sc["weights"], sc["rebalance"])
    if include_benchmark:
        results["BM"] = _run("BM", "벤치마크 SPY 보유", "벤치마크", {BENCHMARK: 100}, "none")
    return results


def summary_table(results: dict) -> pd.DataFrame:
    rows = {}
    for rid, r in results.items():
        if r.status == "ok":
            rows[f"{rid} {r.name}"] = r.metrics
    return pd.DataFrame(rows).T


def annual_table(results: dict) -> pd.DataFrame:
    return pd.DataFrame({f"{r.id} {r.name}": r.annual for r in results.values() if r.status == "ok"}).T
