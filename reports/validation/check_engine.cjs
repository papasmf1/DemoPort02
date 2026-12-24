// M1-M7, L1-L8: site/engine.js vs reference_engine.py and hand-computed samples (read-only).
const fs=require('fs'),os=require('os'),path=require('path'),{execFileSync}=require('child_process');
const {simulate}=require('../../site/engine.js');
global.window={};require('../../site/data.js');const data=window.PRICE_DATA;
const A=(...p)=>p.map(([symbol,weight])=>({symbol,weight}));
const base={benchmark:'SPY',start:'2000-01-01',end:'2026-12-31',initial:10000,monthly:0,interval:12};
const list=[[A(['SPY',100])],[A(['QQQ',100])],[A(['VTI',60],['BND',40])],
 [A(['SPY',50],['TLT',30],['GLD',20]),{monthly:500,interval:1}],[A(['META',50],['SPY',50]),{interval:3,monthly:100}],
 [A(['QQQ',60],['TLT',40]),{interval:0,monthly:1000,start:'2008-03-14',end:'2009-03-09'}],
 [A(['AAPL',33.34],['XOM',33.33],['JNJ',33.33]),{benchmark:'QQQ',interval:3}]];
for(const i of [0,1,3,12]) list.push([A(['VTI',60],['BND',40]),{interval:i,monthly:200}]);
const cfg=list.map(([assets,o])=>({...base,assets,...o}));
const tmp=path.join(os.tmpdir(),'etf-scn-'+process.pid+'.json');fs.writeFileSync(tmp,JSON.stringify(cfg));
const ref=JSON.parse(execFileSync('python3',[path.join(__dirname,'reference_engine.py'),tmp],{maxBuffer:1e8}));fs.unlinkSync(tmp);
let max=0;
cfg.forEach((c,n)=>{const s=simulate(data,c),r=ref[n],end=s.points.at(-1);
  const got={p:{...s.portfolio,final:end.value},b:{...s.index,final:end.reference}};
  if(s.points[0].day!==r.first||end.day!==r.last) console.log('FAIL dates',n);
  for(const k of ['p','b']) for(const m of Object.keys(r[k])){
    let v=got[k][m]; if(m==='best'||m==='worst') v=v[1];
    const e=Math.abs(v-r[k][m])/Math.max(1,Math.abs(r[k][m])); max=Math.max(max,e);
    if(e>1e-6) console.log('FAIL',n,k,m,v,r[k][m]);}
  console.log(n,c.assets.map(a=>a.symbol+a.weight).join('+'),'int',c.interval,'m',c.monthly,r.first,r.last,
    'final',end.value.toFixed(2),'paid',end.paid,'total',(s.portfolio.total*100).toFixed(2),'cagr',(s.portfolio.cagr*100).toFixed(2),
    'vol',(s.portfolio.volatility*100).toFixed(2),'sh',s.portfolio.sharpe.toFixed(2),'mdd',(s.portfolio.mdd*100).toFixed(2));});
console.log('scenarios',cfg.length,'max rel error',max);
// hand sample: prices 100,110,99,120 -> returns +10%, -10%, +21.2121%
const H={X:[['2020-12-30',100],['2020-12-31',110],['2021-01-04',99],['2021-01-05',120]]};
const h=simulate(H,{assets:A(['X',100]),benchmark:'X',start:'2020-01-01',end:'2021-12-31',initial:1000,monthly:0,interval:0});
const rs=[.1,-.1,120/99-1],mean=rs.reduce((a,b)=>a+b)/3,sd=Math.sqrt(rs.reduce((s,r)=>s+(r-mean)**2,0)/2);
for(const [k,got,exp] of [['final',h.points.at(-1).value,1200],['total',h.portfolio.total,.2],['cagr',h.portfolio.cagr,1.2**(365.25/6)-1],
 ['vol',h.portfolio.volatility,sd*Math.sqrt(252)],['sharpe',h.portfolio.sharpe,mean/sd*Math.sqrt(252)],['mdd',h.portfolio.mdd,-.1],
 ['y2020',h.portfolio.annual['2020']-1,.1],['y2021',h.portfolio.annual['2021']-1,120/110-1]])
  console.log('hand',k,got,exp,Math.abs(got-exp)/Math.max(1,Math.abs(exp))<1e-9?'PASS':'FAIL');
// L5 no look-ahead: corrupt every price after the end date
const c={...cfg[3],end:'2015-06-30'};
const mut=Object.fromEntries(Object.entries(data).map(([k,v])=>[k,v.map(([d,p])=>[d,d>c.end?p*7:p])]));
console.log('L5 lookahead',JSON.stringify(simulate(data,c).points)===JSON.stringify(simulate(mut,c).points)?'PASS':'FAIL');
// edge cases
for(const [name,o] of Object.entries({twoDays:{start:'2020-01-02',end:'2020-01-03'},weekendOnly:{start:'2020-01-04',end:'2020-01-05'},
  beforeListing:{assets:A(['META',100]),start:'2000-01-01',end:'2010-01-01'},midMonth:{start:'2020-01-15',end:'2020-03-02',monthly:100}})){
  try{const s=simulate(data,{...cfg[0],...o});console.log(name,s.points[0].day,s.points.at(-1).day,'paid',s.points.at(-1).paid,'cagr',s.portfolio.cagr,'sharpe',s.portfolio.sharpe)}
  catch(e){console.log(name,'error:',e.message)}}
