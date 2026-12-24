const assert = require('node:assert/strict');
const {simulate} = require('../site/engine.js');
function close(actual, expected){
  assert.ok(Math.abs(actual-expected)<1e-8, actual+' != '+expected);
}
const config = {assets:[{symbol:'A',weight:50},{symbol:'B',weight:50}],
  benchmark:'B', start:'2019-01-01', end:'2024-12-31', initial:100, monthly:0, interval:0};
for (const [month,cycles] of [['02',[1]],['04',[1,3]],['01',[1,3,12]]]){
  const days = ['2021-12-30','2021-12-31','2022-'+month+'-01','2022-'+month+'-02'];
  const market = {A:days.map((d,i)=>[d,[100,200,200,100][i]]),
                  B:[[days[0],100],[days[3],100]]};
  for(const interval of [0,1,3,12]){
    const {points,portfolio,index}=simulate(market,{...config,interval,monthly:50});
    const rebalanced=cycles.includes(interval);
    close(points[1].value,150);
    close(points[2].value,200);
    close(points[3].value,rebalanced?150:137.5);
    close(points[3].reference,150);
    close(index.total,0);
    close(portfolio.total,rebalanced?0.125:0.03125);
    close(portfolio.mdd,rebalanced?-0.25:-0.3125);
    close(portfolio.best[1],0.5);
    close(portfolio.worst[1],portfolio.mdd);
  }
}
global.window={};
require('../site/data.js');
const data=window.PRICE_DATA;
const manifest=require('../data/manifest.json').tickers;
assert.deepEqual(Object.keys(data).sort(),Object.keys(manifest).sort());
for(const [symbol,rows] of Object.entries(data)){
  assert.equal(rows.length,manifest[symbol].rows);
  const test=simulate(data,{...config,assets:[{symbol,weight:100}],benchmark:symbol,
    start:'2000-01-01',end:'2026-12-31'});
  const ratio=rows.at(-1)[1]/rows[0][1];
  close(test.portfolio.total,ratio-1);
  close(test.points.at(-1).value,100*ratio);
  close(test.portfolio.cagr,ratio**(31557600000/(Date.parse(rows.at(-1)[0])-Date.parse(rows[0][0])))-1);
}
console.log('PASS: cash flows, missing days, rebalance schedules, annual returns, MDD, '+Object.keys(data).length+' buy-and-hold checks');
