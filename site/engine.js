"use strict";

function summarize(points, key) {
  const returns = points.slice(1).map(p => p[key]);
  const mean = returns.reduce((a,b) => a+b, 0) / returns.length;
  const sd = Math.sqrt(returns.reduce((s,r) => s+(r-mean)**2, 0) / Math.max(1,returns.length-1));
  let growth = 1, peak = 1, mdd = 0;
  const annual = {};
  for (const point of points.slice(1)) {
    const factor = 1 + point[key];
    growth *= factor;
    peak = Math.max(peak,growth);
    mdd = Math.min(mdd,growth/peak-1);
    const year = point.day.slice(0,4);
    annual[year] = (annual[year] ?? 1) * factor;
  }
  const years = (Date.parse(points.at(-1).day)-Date.parse(points[0].day))/86400000/365.25;
  const ranked = Object.entries(annual).map(([year,v]) => [year,v-1]).sort((a,b)=>a[1]-b[1]);
  return {total:growth-1, cagr:growth**(1/years)-1, volatility:sd*Math.sqrt(252),
    sharpe:sd ? mean/sd*Math.sqrt(252) : null, mdd, annual, best:ranked.at(-1), worst:ranked[0]};
}

function simulate(data, {assets, benchmark, start, end, initial, monthly, interval}) {
  const symbols = [...new Set([...assets.map(a=>a.symbol),benchmark])];
  const series = symbols.map(s=>data[s]);
  const from = [start,...series.map(rows=>rows[0][0])].sort().at(-1);
  const to = [end,...series.map(rows=>rows.at(-1)[0])].sort()[0];
  const days = [...new Set(series.flatMap(rows=>rows.map(row=>row[0])))].filter(d=>d>=from && d<=to).sort();
  if (days.length<2) throw Error('선택 종목과 벤치마크의 공통 거래 기간이 이틀 이상이어야 합니다.');
  const cursors = series.map(()=>0);
  const prices = {};
  const points = [];
  let paid = initial, value = initial, reference = initial;
  const holdings = assets.map(()=>0);
  let units = 0;
  for (const day of days) {
    // Each cursor stops at the most recent observed close on or before this day.
    series.forEach((rows,i)=>{
      while (rows[cursors[i]+1]?.[0] <= day) cursors[i]++;
      prices[symbols[i]] = rows[cursors[i]][1];
    });
    const prev = points.at(-1);
    const newMonth = prev && prev.day.slice(0,7)!==day.slice(0,7);
    const deposit = newMonth ? monthly : 0;
    const rebalance = newMonth && interval && (Number(day.slice(5,7))-1)%interval===0;
    const marked = prev ? assets.reduce((s,a,i)=>s+holdings[i]*prices[a.symbol],0) : initial;
    const indexMarked = prev ? units*prices[benchmark] : initial;
    // Measure performance before adding the cash flow at today's close.
    const r = marked/value-1, b = indexMarked/reference-1;
    value = marked+deposit;
    reference = indexMarked+deposit;
    paid += deposit;
    if (!prev || rebalance || deposit) {
      assets.forEach(({symbol,weight},i)=>{
        if (!prev || rebalance) holdings[i] = value*weight/100/prices[symbol];
        else holdings[i] += deposit*weight/100/prices[symbol];
      });
      units = reference/prices[benchmark];
    }
    points.push({day,value,reference,paid,r,b});
  }
  return {points, portfolio:summarize(points,'r'), index:summarize(points,'b'),benchmark};
}

if (typeof module !== 'undefined') module.exports = {simulate};
