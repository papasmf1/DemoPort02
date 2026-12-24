"""Run all portfolio scenarios (10 + SPY benchmark), print a summary, and save CSVs and charts.

Usage (from the project root):
    .venv/bin/python run_backtests.py
Outputs go to outputs/: summary.csv, annual_returns.csv, *.png
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # no window in CLI mode

import pandas as pd  # noqa: E402

from portfolio.charts import save_all  # noqa: E402
from portfolio.config import INITIAL_CAPITAL_KRW  # noqa: E402
from portfolio.engine import annual_table, run_scenarios, summary_table  # noqa: E402

OUT = Path(__file__).resolve().parent / "outputs"


def main():
    results = run_scenarios()
    summary = summary_table(results)
    annual = annual_table(results)

    OUT.mkdir(exist_ok=True)
    summary.to_csv(OUT / "summary.csv", encoding="utf-8-sig")
    annual.to_csv(OUT / "annual_returns.csv", encoding="utf-8-sig")
    charts = save_all(results, OUT)

    pd.set_option("display.width", 220)
    pd.set_option("display.max_columns", 20)
    show = summary[["기간(년)", "총수익률", "CAGR", "연간 변동성", "샤프지수", "최대낙폭(MDD)", "칼마비율"]].copy()
    for col in ["총수익률", "CAGR", "연간 변동성", "최대낙폭(MDD)"]:
        show[col] = (show[col] * 100).map(lambda x: f"{x:,.2f}%")
    show["샤프지수"] = show["샤프지수"].map(lambda x: f"{x:.2f}")
    show["칼마비율"] = show["칼마비율"].map(lambda x: f"{x:.2f}")
    show["기간(년)"] = show["기간(년)"].map(lambda x: f"{x:.1f}")
    print(f"초기 자산: {INITIAL_CAPITAL_KRW:,.0f}원 (환율 미반영, 수익률 기준)\n")
    print(show.to_string())
    print(f"\n저장 위치: {OUT}")
    for p in charts:
        print(f"  - {p.name}")


if __name__ == "__main__":
    main()
