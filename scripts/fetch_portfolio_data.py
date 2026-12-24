"""Fetch extra tickers needed by the portfolio backtest into data/<TICKER>.csv.

Same schema as the existing data: Date,Open,High,Low,Close,AdjClose,Volume.
Run from the project root: .venv/bin/python scripts/fetch_portfolio_data.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TICKERS = ["QLD", "JPEQ", "TSLA", "ARKX", "BOTZ", "QQQ", "SCHD", "SPY", "VTI", "BND", "TLT",
           "IEF", "GLD", "VYM", "XLK", "NVDA", "EFA"]
START = "2000-01-01"
END = "2026-12-31"


def fetch(ticker):
    df = yf.download(ticker, start=START, end=END, auto_adjust=False, progress=False)
    if df.empty:
        raise RuntimeError("no rows")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)
    out = pd.DataFrame({
        "Date": df.index.strftime("%Y-%m-%d"),
        "Open": df["Open"].round(6), "High": df["High"].round(6),
        "Low": df["Low"].round(6), "Close": df["Close"].round(6),
        "AdjClose": df["Adj Close"].round(6), "Volume": df["Volume"].astype("int64"),
    })
    return out.dropna(subset=["AdjClose"])


def main():
    manifest_path = DATA / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest.setdefault("tickers", {})
    for t in TICKERS:
        try:
            out = fetch(t)
            out.to_csv(DATA / f"{t}.csv", index=False)
            manifest["tickers"][t] = {"rows": len(out), "first_date": out.Date.iloc[0],
                                      "last_date": out.Date.iloc[-1], "source": "yfinance",
                                      "fetched_at": datetime.now(timezone.utc).isoformat(), "errors": []}
            print(f"{t}: {len(out)} rows {out.Date.iloc[0]} ~ {out.Date.iloc[-1]}")
        except Exception as exc:  # keep going; record the failure
            manifest["tickers"][t] = {"rows": 0, "errors": [str(exc)]}
            print(f"{t}: FAILED {exc}")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
