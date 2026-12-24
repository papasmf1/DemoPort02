"""Fetch the full ETF/stock universe (from 1985 where available) into data/<NAME>.csv.

Schema: Date,Open,High,Low,Close,AdjClose,Volume. Index sources are saved under
short names (^GSPC -> GSPC.csv, ^IXIC -> IXIC.csv, ^TNX -> TNX.csv, GC=F -> GC.csv).
Run from the project root: .venv/bin/python scripts/fetch_portfolio_data.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yfinance as yf

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
START = "1985-01-01"
END = "2026-12-31"

UNIVERSE = [
    # equity ETFs
    "SPY", "VOO", "VTI", "QQQ", "QQQM", "DIA", "IWM", "VIG", "DGRO", "SCHD", "VYM", "SPYG", "VUG",
    "XLK", "XLF", "XLE", "XLV", "XLY", "XLP", "XLI", "XLU", "XLB", "EFA", "EEM", "VNQ", "QLD",
    "ARKX", "BOTZ", "JPEQ",
    # bond / cash-like / gold ETFs
    "BND", "AGG", "TLT", "IEF", "SHY", "TIP", "LQD", "VGIT", "BIL", "SGOV", "GLD", "IAU",
    # individual stocks
    "AAPL", "MSFT", "AMZN", "GOOGL", "META", "NVDA", "TSLA", "BRK-B", "JPM", "JNJ", "XOM",
]
INDEX_SOURCES = {"^GSPC": "GSPC", "^IXIC": "IXIC", "^TNX": "TNX", "GC=F": "GC"}


def fetch(symbol):
    df = yf.download(symbol, start=START, end=END, auto_adjust=False, progress=False)
    if df.empty:
        raise RuntimeError("no rows")
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.droplevel(1)
    adj = df["Adj Close"] if "Adj Close" in df.columns else df["Close"]
    out = pd.DataFrame({
        "Date": df.index.strftime("%Y-%m-%d"),
        "Open": df["Open"].round(6), "High": df["High"].round(6),
        "Low": df["Low"].round(6), "Close": df["Close"].round(6),
        "AdjClose": adj.round(6), "Volume": df["Volume"].fillna(0).astype("int64"),
    })
    return out.dropna(subset=["AdjClose"])


def main():
    manifest_path = DATA / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() else {}
    manifest.setdefault("tickers", {})
    jobs = [(t, t) for t in UNIVERSE] + list(INDEX_SOURCES.items())
    for symbol, name in jobs:
        try:
            out = fetch(symbol)
            out.to_csv(DATA / f"{name}.csv", index=False)
            manifest["tickers"][name] = {"symbol": symbol, "rows": len(out), "first_date": out.Date.iloc[0],
                                         "last_date": out.Date.iloc[-1], "source": "yfinance",
                                         "fetched_at": datetime.now(timezone.utc).isoformat(), "errors": []}
            print(f"{name}: {len(out)} rows {out.Date.iloc[0]} ~ {out.Date.iloc[-1]}")
        except Exception as exc:
            manifest["tickers"][name] = {"symbol": symbol, "rows": 0, "errors": [str(exc)]}
            print(f"{name}: FAILED {exc}")
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
