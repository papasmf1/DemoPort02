"""Independent backtest (shares-ledger, TWR). Reads scenarios JSON on argv[1], prints results."""
import csv, json, math, statistics, sys, bisect
from datetime import date
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
def load(t):
    return {r["Date"]: float(r["AdjClose"]) for r in csv.DictReader(open(ROOT/"data"/f"{t}.csv"))}
def run(c):
    syms = {a["symbol"] for a in c["assets"]} | {c["benchmark"]}
    P = {s: load(s) for s in syms}; K = {s: sorted(P[s]) for s in syms}
    lo = max([c["start"]] + [K[s][0] for s in syms]); hi = min([c["end"]] + [K[s][-1] for s in syms])
    days = sorted({d for s in syms for d in K[s] if lo <= d <= hi})
    px = lambda s, d: P[s][K[s][bisect.bisect_right(K[s], d) - 1]]
    def sim(weights, rebalance):
        sh, prev, rets, vals = {}, None, [], []
        for d in days:
            new = prev is not None and d[:7] != prev[:7]
            dep = c["monthly"] if new else 0
            if prev is None:
                v = c["initial"]; sh = {s: v*w/px(s, d) for s, w in weights.items()}
            else:
                marked = sum(n*px(s, d) for s, n in sh.items())
                rets.append(marked/vals[-1]-1); v = marked + dep
                if new and rebalance and (int(d[5:7])-1) % rebalance == 0:
                    sh = {s: v*w/px(s, d) for s, w in weights.items()}
                elif dep:
                    for s, w in weights.items(): sh[s] += dep*w/px(s, d)
            vals.append(v); prev = d
        g, peak, mdd, ann = 1, 1, 0, {}
        for d, r in zip(days[1:], rets):
            g *= 1+r; peak = max(peak, g); mdd = min(mdd, g/peak-1); ann[d[:4]] = ann.get(d[:4], 1)*(1+r)
        yrs = (date.fromisoformat(days[-1]) - date.fromisoformat(days[0])).days/365.25
        sd = statistics.stdev(rets)
        return dict(final=vals[-1], total=g-1, cagr=g**(1/yrs)-1, volatility=sd*math.sqrt(252),
                    sharpe=statistics.mean(rets)/sd*math.sqrt(252), mdd=mdd,
                    best=max(ann.values())-1, worst=min(ann.values())-1)
    return dict(first=days[0], last=days[-1],
                p=sim({a["symbol"]: a["weight"]/100 for a in c["assets"]}, c["interval"]),
                b=sim({c["benchmark"]: 1}, 0))
if __name__ == "__main__":
    print(json.dumps([run(c) for c in json.loads(Path(sys.argv[1]).read_text())]))
