"""Run all portfolio scenarios for each investment horizon (1, 2, 5, 10, 20, 30 years).

Usage (from the project root):
    .venv/bin/python run_backtests.py
Outputs go to outputs/<N>y/ (summary.csv, annual_returns.csv, status.csv, *.png)
plus outputs/horizon_cagr.csv and outputs/horizon_cagr.png.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no window in CLI mode

import pandas as pd  # noqa: E402

from portfolio.charts import plot_horizon_heatmap, save_all  # noqa: E402
from portfolio.config import HORIZONS_YEARS, INITIAL_CAPITAL_KRW  # noqa: E402
from portfolio.engine import annual_table, horizon_start, run_scenarios, summary_table  # noqa: E402

OUT = Path(__file__).resolve().parent / "outputs"


def status_table(results):
    rows = []
    for rid, r in results.items():
        rows.append({"id": rid, "name": r.name, "status": r.status,
                     "proxies": "; ".join(r.proxies) if r.proxies else ""})
    return pd.DataFrame(rows)


def print_horizon(years, results):
    summary = summary_table(results)
    print(f"\n===== {years}년 투자 (시작 {results['BM'].metrics.get('시작일', horizon_start(years))}) =====")
    if summary.empty:
        print("계산 가능한 시나리오가 없습니다.")
        return
    show = summary[["총수익률", "CAGR", "연간 변동성", "샤프지수", "최대낙폭(MDD)"]].copy()
    for col in ["총수익률", "CAGR", "연간 변동성", "최대낙폭(MDD)"]:
        show[col] = (show[col] * 100).map(lambda x: f"{x:,.2f}%")
    show["샤프지수"] = show["샤프지수"].map(lambda x: f"{x:.2f}")
    print(show.to_string())
    for rid, r in results.items():
        if r.status != "ok":
            print(f"  [제외] {rid} {r.name}: {r.status}")


def main():
    OUT.mkdir(exist_ok=True)
    by_horizon = {}
    print(f"초기 자산: {INITIAL_CAPITAL_KRW:,.0f}원 (환율·세금·수수료 미반영)")
    for years in HORIZONS_YEARS:
        results = run_scenarios(years=years)
        by_horizon[years] = results
        d = OUT / f"{years}y"
        d.mkdir(exist_ok=True)
        summary_table(results).to_csv(d / "summary.csv", encoding="utf-8-sig")
        annual_table(results).to_csv(d / "annual_returns.csv", encoding="utf-8-sig")
        status_table(results).to_csv(d / "status.csv", index=False, encoding="utf-8-sig")
        save_all({k: v for k, v in results.items() if v.status == "ok"}, d)
        print_horizon(years, results)

    rows = {}
    for years, results in by_horizon.items():
        rows[f"{years}년"] = {rid: (r.metrics["CAGR"] if r.status == "ok" else None) for rid, r in results.items()}
    cagr = pd.DataFrame(rows)
    cagr.to_csv(OUT / "horizon_cagr.csv", encoding="utf-8-sig")
    fig = plot_horizon_heatmap(by_horizon)
    fig.savefig(OUT / "horizon_cagr.png", dpi=130)
    print(f"\n저장 위치: {OUT}")


if __name__ == "__main__":
    main()
