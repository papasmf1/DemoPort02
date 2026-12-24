// S/U: load site/index.html over file:// in headless Chrome (CDP), collect errors, drive the UI.
import {spawn} from 'node:child_process';
import fs from 'node:fs'; import os from 'node:os'; import path from 'node:path';
const root=path.resolve(import.meta.dirname,'../..'), shots=process.argv[2]||os.tmpdir();
const profile=fs.mkdtempSync(path.join(os.tmpdir(),'cdp-'));
const chrome=spawn('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',['--headless=new','--remote-debugging-port=0','--user-data-dir='+profile,'--no-first-run','about:blank']);
const url=await new Promise(res=>chrome.stderr.on('data',d=>{const m=/ws:\/\/\S+/.exec(d);if(m)res(m[0])}));
const port=new URL(url).port;
const target=(await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t=>t.type==='page');
const ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise(r=>ws.onopen=r);
let id=0;const wait={},log=[],requests=[];
ws.onmessage=e=>{const m=JSON.parse(e.data);
  if(m.id)return wait[m.id](m);
  if(m.method==='Runtime.exceptionThrown')log.push('exception '+JSON.stringify(m.params.exceptionDetails));
  if(m.method==='Runtime.consoleAPICalled')log.push('console.'+m.params.type);
  if(m.method==='Log.entryAdded')log.push('log '+m.params.entry.level+' '+m.params.entry.text);
  if(m.method==='Network.requestWillBeSent')requests.push(m.params.request.url);};
const send=(method,params={})=>new Promise(r=>{wait[++id]=r;ws.send(JSON.stringify({id,method,params}))});
const ev=async x=>{const r=await send('Runtime.evaluate',{expression:x,returnByValue:true,awaitPromise:true});
  if(r.result.exceptionDetails){log.push('eval '+r.result.exceptionDetails.exception.description);return}return r.result.result.value};
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const size=(width,height)=>send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false});
const shot=async n=>{const r=await send('Page.captureScreenshot',{captureBeyondViewport:true});fs.writeFileSync(path.join(shots,n+'.png'),Buffer.from(r.result.data,'base64'))};
for(const d of ['Runtime','Log','Network','Page'])await send(d+'.enable');
await size(1366,900);
// Fills every field explicitly so each case is independent of the previous one.
const setup=(o)=>`(()=>{const g=i=>document.getElementById(i);
 const o=${JSON.stringify({weights:[['VTI',60],['BND',40]],start:'2016-01-04',end:'2026-12-22',initial:'10000',monthly:'0',interval:'12',benchmark:'SPY',...o})};
 document.querySelectorAll('#presets button')[0].click();
 while(document.querySelectorAll('#assets .row').length<o.weights.length)g('add').click();
 while(document.querySelectorAll('#assets .row').length>o.weights.length)document.querySelector('#assets .row:last-child button').click();
 document.querySelectorAll('#assets .row').forEach((r,i)=>{r.querySelector('select').value=o.weights[i][0];r.querySelector('input').value=o.weights[i][1]});
 for(const k of ['start','end','initial','monthly','interval','benchmark'])g(k).value=o[k];
 g('error').textContent='';g('settings').dispatchEvent(new Event('input'));g('run').click()})()`;
const t0=Date.now();await send('Page.navigate',{url:'file://'+root+'/site/index.html'});
for(let i=0;i<100&&!await ev("document.getElementById('results')&&!document.getElementById('results').hidden");i++)await sleep(100);
console.log('load+first run ms',Date.now()-t0);
const state=`(()=>{const g=i=>document.getElementById(i);return{error:g('error').textContent,range:g('range').textContent,balance:g('balance').textContent,gain:g('gain').textContent,paid:g('paid').textContent,ref:g('reference').textContent,
 weights:[...document.querySelectorAll('#assets .row')].map(r=>r.querySelector('select').value+':'+r.querySelector('input').value).join(' '),
 metrics:[...document.querySelectorAll('.metric')].map(m=>m.innerText.replace(/\\n/g,' ')).join(' | '),years:g('years').rows.length,paths:g('chart').querySelectorAll('path').length,
 nan:/NaN|Infinity|undefined/.test(document.body.innerText+g('chart').innerHTML),bench:g('benchmark').value,form:g('settings').checkValidity(),note:g('note').textContent}})()`;
const show=async n=>console.log(n,JSON.stringify(await ev(state)));
await show('U1 default');await shot('initial');
await ev("document.getElementById('reset-btn').click()");await show('U1 after reset click');
const snap=`JSON.stringify([...['start','end','initial','monthly','interval','benchmark'].map(i=>document.getElementById(i).value),[...document.querySelectorAll('#assets .row')].map(r=>r.querySelector('select').value+':'+r.querySelector('input').value).join(' '),document.getElementById('balance').textContent,document.getElementById('versus').textContent,document.getElementById('note').textContent,document.getElementById('error').textContent])`;
const first=await ev(snap);console.log('F1 first load',first);
await ev(setup({weights:[['QQQ',100]],start:'2010-01-04',initial:'5000',monthly:'100',interval:'3',benchmark:'AAPL'}));console.log('F1 changed',await ev(snap));
await ev("document.getElementById('reset-btn').click()");const back=await ev(snap);console.log('F1 after reset',back,'same as first load:',back===first);
await send('Page.reload');await sleep(1500);console.log('F1 after reload same:',await ev(snap)===first);
for(const i of ['0','3']){await ev(setup({interval:i,monthly:'200',start:'2000-01-01'}));await show('U3 interval '+i)}
await ev(setup({}));await show('U1 manual');await shot('desktop');
for(const [i,n] of ['60/40','SP500','NDX'].entries()){await ev(`document.querySelectorAll('#presets button')[${i}].click();document.getElementById('run').click()`);await show('U2 '+n)}
const cases={'U3 monthly':{end:'2026-12-22',weights:[['SPY',50],['TLT',30],['GLD',20]],start:'2000-01-01',monthly:500,interval:'1'},
 'U4 bench QQQ':{benchmark:'QQQ'},
 'U6 sum90':{weights:[['SPY',90]]},'U6 negative':{weights:[['SPY',150],['BND',-50]]},'U6 zeroWeight':{weights:[['SPY',100],['BND',0]]},
 'U6 duplicate':{weights:[['SPY',50],['SPY',50]]},'U6 start>end':{start:'2020-01-01',end:'2019-01-01'},'U6 emptyStart':{start:''},
 'U6 initial0':{initial:'0'},'U6 initialNeg':{initial:'-100'},'U6 initialEmpty':{initial:''},'U6 monthlyNeg':{monthly:'-100'},'U6 monthlyEmpty':{monthly:''},
 'U6 preListing':{weights:[['META',100]],start:'2000-01-01',end:'2005-01-01'},'U6 oneDay':{start:'2020-01-04',end:'2020-01-06'},
 'U6 twoDays':{start:'2020-01-02',end:'2020-01-03'},'U6 hugeInitial':{initial:'1000000000000'}};
for(const [n,o] of Object.entries(cases)){await ev(setup(o));await show(n);
 if(n==='U6 hugeInitial'||n==='U3 monthly')await shot(n.split(' ')[1])}
await ev(setup({}));
console.log('keyboard',await ev(`(()=>{const p=document.getElementById('plot');p.focus();p.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowLeft'}));return document.getElementById('tooltip').innerText})()`));
console.log('help',await ev("document.getElementById('help').click();const o=document.getElementById('guide').open;document.querySelector('#guide button').click();[o,document.getElementById('guide').open]+''"));
console.log('csv',await ev(`new Promise(r=>{const c=URL.createObjectURL;URL.createObjectURL=b=>{b.text().then(t=>r([t.split('\\r\\n').length,t.split('\\r\\n')[0],t.split('\\r\\n').at(-1)]));return c(b)};HTMLAnchorElement.prototype.click=()=>{};document.getElementById('download').click()})`));
for(const [w,h] of [[1000,800],[768,900],[390,844],[320,700]]){await size(w,h);await sleep(400);
 console.log('width',w,await ev("JSON.stringify({scroll:document.documentElement.scrollWidth,client:document.documentElement.clientWidth})"));await shot('w'+w);console.log('overflow',w,await ev("JSON.stringify([...document.querySelectorAll('header *,main>*,article,section .heading,#download,#help,form')].map(e=>[e.tagName+'#'+e.id,Math.round(e.getBoundingClientRect().right)]).filter(a=>a[1]>document.documentElement.clientWidth))"))}
console.log('requests',[...new Set(requests)].map(u=>u.replace('file://'+root,'')));
console.log('errors/console',log.length,[...new Set(log.map(l=>{try{const d=JSON.parse(l.slice(10));return d.text+' @'+d.url.split('/').pop()+':'+(d.lineNumber+1)}catch{return l}}))]);
ws.close();chrome.kill();await new Promise(r=>chrome.on('exit',r));fs.rmSync(profile,{recursive:true,force:true,maxRetries:5});
