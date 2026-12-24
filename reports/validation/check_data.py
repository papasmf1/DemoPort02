"""D1-D12: read-only checks of data/*.csv and manifest.json."""
import csv, json, math, re
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
T = ("SPY QQQ DIA IWM VTI VOO EFA EEM VNQ GLD TLT IEF AGG BND SCHD VYM XLK XLF XLE XLV XLY XLP XLI XLU XLB "
     "AAPL MSFT AMZN GOOGL NVDA META BRK-B JPM JNJ XOM").split()
HEADER = "Date,Open,High,Low,Close,AdjClose,Volume".split(",")
files = {p.stem for p in (ROOT/"data").glob("*.csv")}
print("D1 missing", sorted(set(T)-files), "extra", sorted(files-set(T)))
man = json.load(open(ROOT/"data/manifest.json"))["tickers"]
data, bad = {}, {k: [] for k in ["D2","D3","D4","D5","D6","D12"]}
for t in T:
    with open(ROOT/"data"/f"{t}.csv", newline="") as f:
        r = csv.reader(f); h = next(r)
        if h != HEADER: bad["D2"].append((t, h))
        rows = list(r)
    out, prev = [], None
    for x in rows:
        try:
            assert re.fullmatch(r"\d{4}-\d\d-\d\d", x[0]); d = date.fromisoformat(x[0])
        except Exception: bad["D3"].append((t, x)); continue
        if prev and d <= prev: bad["D3"].append((t, x[0]))
        prev = d
        if not date(2000,1,1) <= d < date(2026,12,24) or d.weekday() > 4: bad["D4"].append((t, x[0]))
        try:
            o,hi,lo,c,a,v = map(float, x[1:])
            assert all(math.isfinite(z) for z in (o,hi,lo,c,a,v)) and min(o,hi,lo,c,a) > 0 and v >= 0
        except Exception: bad["D5"].append((t, x)); continue
        tol = 1e-6*c
        if lo > min(o,c)+tol or hi < max(o,c)-tol: bad["D6"].append((t, x[0], o,hi,lo,c))
        out.append((d,o,hi,lo,c,a,v))
    data[t] = out
    m = man.get(t, {})
    real = {"rows": len(rows), "first_date": rows[0][0], "last_date": rows[-1][0]}
    for k in ["rows","first_date","last_date","source","fetched_at","errors"]:
        if k not in m or (k in real and m[k] != real[k]) or (k=="errors" and m[k]): bad["D12"].append((t,k,m.get(k),real.get(k)))
for k,v in bad.items(): print(k, len(v), v[:8])
cal = sorted({r[0] for v in data.values() for r in v})
gaps = [(str(a),str(b)) for a,b in zip(cal,cal[1:]) if (b-a).days > 4]
print("calendar", len(cal), cal[0], cal[-1], "gaps>4d", gaps)
for t,v in data.items():
    ds = {r[0] for r in v}
    miss = [str(d) for d in cal if v[0][0] <= d <= v[-1][0] and d not in ds]
    if miss: print("D7", t, len(miss), miss[:10])
print("D8/D9", {t:(str(v[0][0]),str(v[-1][0])) for t,v in data.items() if str(v[0][0])!="2000-01-03" or str(v[-1][0])!="2026-12-22"})
big, jumps = [], []
for t,v in data.items():
    for p,q in zip(v,v[1:]):
        ch = q[5]/p[5]-1
        if abs(ch) > .3: big.append((t,str(q[0]),round(ch,3)))
        rr = (q[5]/q[4])/(p[5]/p[4])-1
        if abs(rr) > .05: jumps.append((t,str(q[0]),round(rr,3),p[4],q[4]))
print("D10", len(big), big); print("D11 ratio jumps", len(jumps), jumps)
print("D11 first AdjClose/Close", {t: round(v[0][5]/v[0][4],3) for t,v in data.items()})
print("D11 last ratio !=1", [t for t,v in data.items() if abs(v[-1][5]/v[-1][4]-1)>1e-3])
print("zero-volume", {t:n for t,v in data.items() if (n:=sum(r[6]==0 for r in v))})
flat={t:n for t,v in data.items() if (n:=sum(all(p[i]==q[i] for i in (1,2,3,4,6)) for p,q in zip(v,v[1:])))}
print("duplicated-bars", flat)
