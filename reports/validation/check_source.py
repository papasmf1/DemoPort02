"""Re-download from yfinance (read-only) and compare with data/*.csv."""
import csv, json
from pathlib import Path
import yfinance as yf
ROOT = Path(__file__).resolve().parents[2]
ticks = list(json.load(open(ROOT/"data/manifest.json"))["tickers"])
df = yf.download(ticks, start="2000-01-01", end="2027-01-01", auto_adjust=False, progress=False, group_by="ticker")
print("source last date", str(df.index.max().date()))
worst = {}; last = {}
for t in ticks:
    s = df[t].dropna(subset=["Adj Close"])
    src = {str(i.date()): (float(r["Close"]), float(r["Adj Close"])) for i, r in s.iterrows()}
    loc = {r["Date"]: (float(r["Close"]), float(r["AdjClose"])) for r in csv.DictReader(open(ROOT/"data"/f"{t}.csv"))}
    last[t] = max(src)
    common = sorted(set(src) & set(loc))
    worst[t] = (max(abs(loc[d][0]/src[d][0]-1) for d in common), max(abs(loc[d][1]/src[d][1]-1) for d in common),
                len(set(src)-set(loc)), sorted(set(src)-set(loc))[-3:], len(set(loc)-set(src)))
print("source last per ticker", sorted(set(last.values())))
print("max Close diff", max(v[0] for v in worst.values()), "max AdjClose diff", max(v[1] for v in worst.values()))
print("AdjClose diff >0.1%", {t: v[1] for t, v in worst.items() if v[1] > 1e-3})
print("in source not local", {t: (v[2], v[3]) for t, v in worst.items() if v[2]})
print("in local not source", {t: v[4] for t, v in worst.items() if v[4]})
