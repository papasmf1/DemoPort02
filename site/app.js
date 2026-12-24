"use strict";
const $ = id=>document.getElementById(id);
const data = window.PRICE_DATA || {};
const symbols = Object.keys(data);
const options = symbols.map(s=>`<option>${s}</option>`).join('');
const presets = [[['VTI',60],['BND',40]],[['SPY',100]],[['QQQ',100]]];
const colors = ['#009d87','#5676df','#e9a544','#b16ec3','#51afce'];
const latest = symbols.map(s=>data[s].at(-1)[0]).sort().at(-1);
const format = new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'});
const cash = n=>format.format(n);
const pct = n=>Number.isFinite(n) ? (n>0.00005?'+':'')+(n*100).toFixed(2)+'%' : '—';
const sign = n=>n<0?'negative':'positive';
let result;

function assets(){
  return [...$('assets').children].map(row=>({
    symbol:row.querySelector('select').value,weight:Number(row.querySelector('input').value)
  }));
}
function totalWeight(list){
  return list.reduce((s,a)=>s+Math.round(a.weight*100),0)/100;
}
function update(){
  const list = assets();
  const total = totalWeight(list);
  $('sum').textContent = total+'%';
  $('sum').className = sign(total===100?1:-1);
  $('bar').innerHTML = list.map((a,i)=>{
    const color = colors[i%colors.length];
    const row = $('assets').children[i];
    row.querySelector('i').style.background = color;
    row.querySelector('button').disabled = list.length===1;
    return `<div style="width:${a.weight}%;background:${color}"></div>`;
  }).join('');
  $('add').disabled = list.length>=symbols.length;
  presets.forEach((pairs,i)=>{
    const button = $('presets').children[i];
    button.disabled = pairs.some(([s])=>!data[s]);
    const active = pairs.length===list.length && pairs.every(([s,w],j)=>s===list[j].symbol && w===list[j].weight);
    button.classList.toggle('active',active);
    button.setAttribute('aria-pressed',active);
  });
  $('error').textContent = '';
  if(result) $('note').textContent = '설정이 변경되었습니다. 백테스트를 실행하면 결과가 갱신됩니다.';
}
function addRow(symbol,weight){
  const row = document.createElement('div');
  row.className = 'row';
  row.innerHTML = `<i></i><select aria-label="종목">${options}</select>
    <span class="weight"><input aria-label="비중 (%)" type="number" min="0.01" max="100" step="0.01" value="${weight}" required></span>
    <button type="button" class="remove" aria-label="종목 삭제">×</button>`;
  row.querySelector('select').value = symbol;
  row.querySelector('button').onclick = ()=>{row.remove();update()};
  $('assets').append(row);
}
function choose(pairs){
  $('assets').replaceChildren();
  pairs.forEach(([s,w])=>addRow(s,w));
  update();
}
function reset(){
  $('settings').reset();
  $('start').value = '2016-01-04';
  $('end').value = latest;
  $('benchmark').value = data.SPY?'SPY':symbols[0];
  choose(data.VTI && data.BND ? presets[0] : [[$('benchmark').value,100]]);
  run();
}
function run(){
  const list = assets();
  if(new Set(list.map(a=>a.symbol)).size!==list.length) return $('error').textContent='중복된 종목을 변경해 주세요.';
  if(totalWeight(list)!==100) return $('error').textContent='비중 합계를 100%로 맞춰 주세요.';
  const start = $('start').value, end = $('end').value;
  if(start>=end) return $('error').textContent='종료일은 시작일보다 늦어야 합니다.';
  try {
    result = simulate(data,{assets:list,benchmark:$('benchmark').value,start,end,
      initial:+$('initial').value,monthly:+$('monthly').value,interval:+$('interval').value});
  } catch(e){$('error').textContent=e.message;return}
  $('error').textContent='';
  $('results').hidden=false;
  const {points,portfolio,index,benchmark} = result;
  const first = points[0], last = points.at(-1);
  $('range').textContent = first.day+' ~ '+last.day;
  $('note').textContent = first.day!==start || last.day!==end ? '선택 종목과 벤치마크의 공통 거래일에 맞춰 기간을 조정했습니다.' : '';
  document.querySelectorAll('.comparison').forEach(el=>el.textContent=benchmark);
  $('versus').textContent='하단 수치 · '+benchmark;
  $('balance').textContent=cash(last.value);
  $('gain').textContent=pct(portfolio.total);
  $('gain').className=sign(portfolio.total);
  $('paid').textContent=cash(last.paid);
  $('profit').textContent=cash(last.value-last.paid);
  $('profit').className=sign(last.value-last.paid);
  $('reference').textContent=cash(last.reference);
  const metrics = {total:'총수익률',cagr:'연복리수익률 (CAGR)',volatility:'연간 변동성',sharpe:'샤프지수',
    mdd:'최대낙폭 (MDD)',best:'최고 연도',worst:'최저 연도',final:'최종 자산'};
  $('metrics').innerHTML=Object.entries(metrics).map(([key,label])=>{
    function display(stats){
      const n=stats[key];
      if(key==='final') return cash(stats===portfolio?last.value:last.reference);
      if(key==='sharpe') return n?.toFixed(2) ?? '—';
      return Array.isArray(n)?pct(n[1])+'<em>'+n[0]+'</em>':pct(n);
    }
    return `<div class="metric">${label}<strong>${display(portfolio)}</strong><span>${display(index)}</span></div>`;
  }).join('');
  const ends = {};
  points.forEach(p=>ends[p.day.slice(0,4)] = p.value);
  $('years').innerHTML=Object.keys(portfolio.annual).reverse().map(y=>{
    const a=portfolio.annual[y]-1, b=index.annual[y]-1;
    return `<tr><td>${y}</td><td class="${sign(a)}">${pct(a)}</td><td>${pct(b)}</td><td>${pct(a-b)}p</td><td>${cash(ends[y])}</td></tr>`;
  }).join('');
  draw();
}

function draw(){
  if(!result) return;
  const {points,benchmark}=result;
  const plot=$('plot'),tip=$('tooltip');
  const width=plot.clientWidth || 720,height=plot.clientHeight || 260;
  const low=Math.min(...points.map(p=>Math.min(p.value,p.reference)));
  const high=Math.max(...points.map(p=>Math.max(p.value,p.reference)));
  const raw=(high-low || high)/4;
  const base=10**Math.floor(Math.log10(raw));
  const step=[1,1.5,2,2.5,3,4,5,6,8,10].find(n=>n*base>=raw)*base;
  const min=Math.max(0,Math.floor(low/step)*step-(low===high?step:0));
  const max=Math.ceil(high/step)*step+(low===high?step:0);
  const tick=n=>'$'+n.toLocaleString('en-US',{notation:max>=100000?'compact':'standard',maximumFractionDigits:step<1?3:2});
  const left=tick(max).length*7+13,right=width-12,bottom=height-28;
  const x=i=>left+i/(points.length-1)*(right-left);
  const y=v=>bottom-(v-min)/(max-min)*(bottom-10);
  let svg='<defs><linearGradient id="shade" x2="0" y2="1"><stop stop-color="#16b69d" stop-opacity=".2"/><stop offset="1" stop-color="#16b69d" stop-opacity=".015"/></linearGradient></defs>';
  for(let j=0;j<=Math.round((max-min)/step);j++){
    const v=min+j*step;
    svg+=`<path d="M${left} ${y(v)}H${right}" stroke="#e4eaf0" stroke-dasharray="4 4"/><text x="${left-10}" y="${y(v)+4}" text-anchor="end">${tick(v)}</text>`;
  }
  const length=Date.parse(points.at(-1).day)-Date.parse(points[0].day);
  const labels=length>31557600000*3?4:length>15552000000?7:10;
  const count=Math.min(points.length-1,Math.max(1,Math.floor((right-left)/(labels*7+28))),labels===4?Math.floor(length/31557600000):10);
  const used=new Set();
  for(let j=0;j<=count;j++){
    const i=Math.round(j/count*(points.length-1)),label=points[i].day.slice(0,labels);
    if(!used.has(label)) svg+=`<text x="${x(i)}" y="${height-5}" text-anchor="${j===0?'start':j===count?'end':'middle'}">${label}</text>`;
    used.add(label);
  }
  const line=key=>'M'+points.map((p,i)=>x(i).toFixed(2)+','+y(p[key]).toFixed(2)).join('L');
  const path=line('value');
  svg+=`<path d="${path}V${bottom}H${left}Z" fill="url(#shade)"/>
    <path d="${line('reference')}" stroke="#806de0" stroke-width="1.8" stroke-dasharray="5 3" fill="none"/>
    <path d="${path}" fill="none" stroke="#009881" stroke-width="2.2" stroke-linejoin="round"/>
    <g id="cursor"><path stroke="#8c9caf" stroke-dasharray="3 3"/><circle r="4.5" fill="#009881" stroke="white"/><circle r="4" fill="#806de0" stroke="white"/></g>`;
  $('chart').innerHTML=`<g font-size="11" fill="#64758b">${svg}</g>`;
  let selected=points.length-1;
  function show(i,visible=true){
    selected=Math.max(0,Math.min(points.length-1,i));
    const p=points[selected], cx=x(selected), cursor=$('cursor');
    cursor.setAttribute('transform','translate('+cx+' 0)');
    cursor.children[0].setAttribute('d',visible?'M0 8V'+bottom:'');
    cursor.children[1].setAttribute('cy',y(p.value));
    cursor.children[2].setAttribute('cy',y(p.reference));
    tip.hidden=!visible;
    if(!visible)return;
    tip.innerHTML=`<b>${p.day}</b><br>포트폴리오　${cash(p.value)}<br>${benchmark}　${cash(p.reference)}`;
    tip.style.left=Math.max(0,cx+tip.offsetWidth+12>width?cx-tip.offsetWidth-10:cx+10)+'px';
  }
  plot.onpointermove=e=>show(Math.round((e.clientX-plot.getBoundingClientRect().left-left)/(right-left)*(points.length-1)));
  plot.onblur=plot.onpointerleave=()=>show(points.length-1,false);
  plot.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();show(selected+(e.key==='ArrowLeft'?-1:1))}};
  show(selected,false);
}

$('help').onclick=()=>$('guide').showModal();
$('guide').querySelector('button').onclick=()=>$('guide').close();
$('download').onclick=()=>{
  const csv=['Date,Portfolio,'+result.benchmark+',Contributions',...result.points.map(p=>[p.day,p.value.toFixed(2),p.reference.toFixed(2),p.paid.toFixed(2)].join(','))];
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([csv.join('\r\n')],{type:'text/csv'}));
  a.download='backtest.csv';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
};
if(symbols.length){
  $('status').textContent=symbols.length+'개 종목 · '+latest;
  $('benchmark').innerHTML=options;
  $('settings').oninput=update;
  $('settings').onsubmit=e=>{e.preventDefault();run();if(!$('error').textContent && innerWidth<=910 && $('results').scrollIntoView)$('results').scrollIntoView()};
  $('reset-btn').onclick=reset;
  [...$('presets').children].forEach((button,i)=>button.onclick=()=>choose(presets[i]));
  $('add').onclick=()=>{
    const current=assets().map(a=>a.symbol);
    addRow(symbols.find(s=>!current.includes(s)),'');
    update();
  };
  if (window.ResizeObserver) new ResizeObserver(draw).observe($('plot'));
  else window.addEventListener('resize',draw);
  reset();
}else{
  $('status').textContent='데이터 없음';
  $('error').textContent='CSV 수집 후 python3 scripts/build_data.py를 실행하고 새로고침하세요.';
  $('settings').querySelectorAll('button,input,select').forEach(el=>el.disabled=true);
}
