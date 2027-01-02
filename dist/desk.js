function clock42(end,now=Date.now()){
 const left=Math.ceil((Date.parse(end)-now)/1000)
 if(!Number.isFinite(left))return 'Oczekiwanie na dane'
 if(left<=0)return 'Test zakończony'
 const pad=n=>String(n).padStart(2,'0')
 return 'Pozostało '+[Math.floor(left/3600),Math.floor(left/60)%60,left%60].map(pad).join(':')
}
const labels={A:'Bazowa',B:'Prognoza ≥ 70%',C:'Prognoza ≥ 80%',D:'Prognoza ≥ 90%',E:'Przewaga ≥ 5%',F:'Przewaga ≥ 10%',G:'Tylko na żywo',H:'Stawka 100–300 zł',I:'AKO · 2 mecze',J:'Automatyczna'}
const sports={football:'Piłka nożna',nba:'NBA',nhl:'NHL',cs2:'CS2',dota:'Dota 2',tennis:'Tenis'}
const $=id=>document.getElementById(id)
const esc=v=>String(v).replace(/[&<>"']/g,c=>'&#'+c.charCodeAt(0)+';')
const money=v=>(v/100).toLocaleString('pl-PL',{style:'currency',currency:'PLN'})
const pct=v=>v==null?'—':v.toLocaleString('pl-PL',{maximumFractionDigits:2})+'%'
const date=s=>s?new Date(s).toLocaleString('pl-PL',{timeZone:'Europe/Warsaw',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'}):'—'
const gain=v=>`<b class="${v>0?'plus':v<0?'minus':''}">${v>0?'+':''}${money(v)}</b>`
const stat=(label,value)=>`<div><small>${label}</small><strong>${value}</strong></div>`
let trial,key='A',closed=false,sport='',busy=false,offline=false
function curve(values,net){
 if(values.length<2)return ''
 const low=Math.min(...values),range=Math.max(...values)-low||1
 const pts=values.map((v,i)=>[i*400/(values.length-1),77-(v-low)*72/range].join(',')).join(' ')
 return `<svg class="chart ${net<0?'minus':'plus'}" viewBox="0 0 400 82" preserveAspectRatio="none" role="img" aria-label="Saldo po kolejnych rozliczeniach">
 <defs><linearGradient id="fade" x2="0" y2="1"><stop stop-color="currentColor" stop-opacity=".25"/><stop offset="1" stop-color="currentColor" stop-opacity="0"/></linearGradient></defs>
 <polygon points="0,82 ${pts} 400,82" fill="url(#fade)"/><polyline points="${pts}" stroke="currentColor" stroke-width="2.5" vector-effect="non-scaling-stroke" fill="none"/></svg>`
}
function ticket(x,idx){
 const result=x.ret==null?money(x.stake):x.void?'Zwrot':gain(x.ret-x.stake)
 const legs=x.legs.map(id=>idx.get(id))
 const body=legs.map(r=>`<div class="leg"><small>${esc(sports[r.sport]||r.sport)} · ${date(r.kick||r.at)}${r.phase==='in'?' · Typ na żywo':''}</small>
 <strong>${esc(r.name)}</strong><div class="pick">Typ · ${esc(r.pick)} <b>× ${Number(r.od).toLocaleString('pl',{minimumFractionDigits:2})}</b></div></div>`).join('')
 const info=legs.map(r=>`<p>${esc(r.book)} · Prognoza ${pct(r.p*100)}${r.result!=null?' · Wynik '+esc(Array.isArray(r.result)?r.result.join(' : '):r.result):''}<br>${esc((r.notes||[]).join(' · '))}</p>`).join('')
 return `<details data-id="${esc(JSON.stringify(x.legs))}"><summary><div>${body}</div><aside><small>${x.ret==null?'Stawka':'Wynik'}</small>${result} <i></i></aside></summary><div class="info">Postawiono ${date(x.at)} · ${money(x.stake)}${x.ret!=null?' · Wypłata '+money(x.ret):''}${info}</div></details>`
}
function view(t){
 const a=t.accounts[key],idx=new Map(t.rows.map(r=>[r.id,r]))
 const bets=t.slips.filter(x=>x.k===key)
 const list=done=>bets.filter(x=>(x.ret!=null)===done&&(!sport||x.legs.some(id=>idx.get(id).sport===sport))).sort((x,y)=>Date.parse(y.settled||y.at)-Date.parse(x.settled||x.at))
 const cards=rows=>rows.map(x=>ticket(x,idx)).join('')||'<p class="empty">Brak kuponów w tym widoku.</p>'

  const options=[...new Set(bets.flatMap(x=>x.legs.map(id=>idx.get(id).sport)))]
 if(!options.includes(sport))sport=''
 const filters=`<div class="filters"><button data-filter="open" aria-pressed="${!closed}">Otwarte (${a.open})</button><button data-filter="closed" aria-pressed="${closed}">Rozliczone (${a.count-a.open})</button></div>
  ${options.length>1?`<select id="sport" aria-label="Dyscyplina"><option value="">Wszystkie dyscypliny</option>${options.map(s=>`<option value="${esc(s)}" ${sport===s?'selected':''}>${esc(sports[s]||s)}</option>`).join('')}</select>`:''}`
 const n=a.wins+a.losses

 const tiles=`<div class="modes" role="group" aria-label="Strategie">${Object.entries(labels).map(([k,name])=>
  `<button data-key="${k}" aria-pressed="${key===k}"><span>${name}</span>${gain(t.accounts[k].net)}</button>`).join('')}</div>`
 const report=`<details data-id="report" class="report"><summary>Statystyki <span>${labels[key]} <i></i></span></summary><div class="inside"><section class="stats">${stat('Trafione',a.wins)}${stat('Przegrane',a.losses)}${stat('Zwroty',a.void)}</section>
  <h2>Wynik dzienny</h2>${Object.entries(a.days).reverse().map(([d,v])=>`<div class="line">${esc(d.split('-').reverse().join('.'))}${gain(v)}</div>`).join('')||'<p>Brak rozliczeń</p>'}
  <div class="line">ROI <b>${pct(a.roi)}</b></div></div></details>`
 return `<section class="wallet"><div class="balance"><small>Saldo · ${labels[key]}</small><strong>${money(a.balance)}</strong>${gain(a.net)}</div>${curve(a.curve,a.net)}
 <div class="stats">${stat('Dostępne',money(a.free))}${stat('W grze',money(a.held))}${stat('Trafność',pct(n?100*a.wins/n:null))}</div></section>
 ${tiles}${report}${filters}${cards(list(closed))}`
}
function tick(){
 if(!trial)return
 $('clock50').textContent=clock42(trial.end)
 const end=Date.parse(trial.end),start=Date.parse(trial.start),now=Date.now()
 $('progress').style.width=Math.min(100,Math.max(0,100*(now-start)/(end-start)))+'%'
 const warning=offline?'Brak połączenia':trial.issues.length?'Niepełne dane':trial.closed?'':now>=end?'Trwa rozliczanie':now-Date.parse(trial.lastScan)>900000?'Dane opóźnione':''
 $('status').textContent=(warning?warning+' · ':'')+'Ostatni skan '+date(trial.lastScan)
 $('status').className=warning?'warning':''
}
function render(){
 if(!trial)return
 const open=new Set([...document.querySelectorAll('details[open]')].map(d=>d.dataset.id))
 $('board').hidden=false
 $('content').innerHTML=view(trial)
 document.querySelectorAll('details').forEach(d=>d.open=open.has(d.dataset.id))
 tick()
}
function choose(k){key=k;localStorage.strategy50=k;sport='';render()}
async function read(url,backup=false){
 const r=await fetch(url+'?v='+Date.now(),{cache:'no-store',signal:AbortSignal.timeout(12000),headers:backup?{Accept:'application/vnd.github.raw+json'}:{}})
 if(!r.ok)throw Error()
 const t=(await r.json()).trial50
 if(!t?.accounts?.A||!Date.parse(t.lastScan)||!Date.parse(t.end))throw Error()
 return t
}
async function refresh(){
 if(busy)return
 busy=true
 $('refresh').disabled=true
 try{
  let next=await read(window.ledgerURL).catch(()=>null)
  if(!next||(!next.closed&&Date.now()-Date.parse(next.lastScan)>600000)){
   const alt=await read('https://api.github.com/repos/bsmotionstudio-bot/forma-demo-bot/contents/ledger.json',true).catch(()=>null)
   if(alt&&(!next||Date.parse(alt.lastScan)>Date.parse(next.lastScan)))next=alt
  }
  if(!next)throw Error()
  offline=false
  if(!trial||Date.parse(next.lastScan)>=Date.parse(trial.lastScan)){
   const changed=!trial||trial.scans!==next.scans||trial.closed!==next.closed||trial.lastScan!==next.lastScan
   trial=next
   if(changed)render()
   welcome()
   try{localStorage.cache50=JSON.stringify(trial)}catch{}
   if(localStorage.alerts2&&window.Notification?.permission==='granted'&&trial.audit.n>Number(localStorage.last50||0)&&navigator.serviceWorker){
    localStorage.last50=trial.audit.n
    navigator.serviceWorker.ready.then(reg=>reg.showNotification('FORMA 5.0 · Demo',{body:'Rozstrzygnięte mecze: '+trial.audit.n,tag:'forma-50'})).catch(()=>{})
   }
  }
 }catch{
  offline=true
  if(!trial)$('status').textContent='Brak danych 5.0. Spróbuj odświeżyć.'
 }finally{tick();busy=false;$('refresh').disabled=false}
}
let onEntry=true
function settlements(t,k,seen){
 const id=x=>JSON.stringify([x.at,x.legs])
 const fresh=t.slips.filter(x=>x.k===k&&Number.isInteger(x.ret)&&!seen.has(id(x)))
 const wins=fresh.filter(x=>x.ret>x.stake)
 const total=xs=>xs.reduce((s,x)=>s+x.ret-x.stake,0)
 return {wins,profit:total(wins),net:total(fresh),ids:fresh.map(id)}
}
function welcome(){
 if(!onEntry||document.hidden||!trial||$('demoWin'))return
 const storage='wins50:'+trial.start+':'+key
 let seen=new Set()
 try{seen=new Set(JSON.parse(localStorage.getItem(storage)||'[]'))}catch{}
 const {wins,profit,net,ids}=settlements(trial,key,seen)
 onEntry=false
 if(wins.length){
  const box=document.createElement('dialog')
  box.id='demoWin'
  box.setAttribute('aria-labelledby','winTitle')
  const rows=new Map(trial.rows.map(r=>[r.id,r.name]))
  box.innerHTML=`<div class="celebrate">
  <small>FORMA · DEMO · ${labels[key]}</small>
  <div class="cup" aria-hidden="true">🏆</div>
  <h2 id="winTitle">Wygrane kupony · ${wins.length}</h2>
  <div class="prize">${gain(profit)}</div>
  <small>Zysk z wygranych po odjęciu stawek</small>
  <div class="overall">Bilans nowych rozliczeń ${gain(net)}</div>
  <div class="winners">${wins.reverse().map(x=>`<div class="line"><span>${x.legs.map(i=>esc(rows.get(i))).join(' + ')}</span>${gain(x.ret-x.stake)}</div>`).join('')}</div>
  <button autofocus>Zamknij</button></div>`
  document.body.append(box)
  box.onclose=()=>box.remove()
  box.querySelector('button').onclick=()=>box.close()
  box.showModal()
  if(box.animate&&!matchMedia('(prefers-reduced-motion: reduce)').matches){
   box.animate([{opacity:0,transform:'translateY(24px) scale(.9)'},{opacity:1,transform:'none'}],{duration:380,easing:'ease-out'})
   box.querySelector('.cup').animate([{transform:'scale(.4) rotate(-16deg)'},{transform:'scale(1.14) rotate(6deg)'},{transform:'none'}],{duration:650})
   for(let i=0;i<36;i++){
    const bit=document.createElement('i')
    bit.style.cssText='position:absolute;pointer-events:none;top:-15px;width:6px;height:11px;left:'+Math.random()*100+'%;background:'+['#68ebbf','#ffce63','#9cbfff'][i%3]
    box.firstChild.append(bit)
    bit.animate([{transform:'translateY(0)'},{transform:'translate('+((Math.random()-.5)*140)+'px,540px) rotate(540deg)',opacity:0}],{duration:1400+Math.random()*1100,delay:Math.random()*360}).onfinish=()=>bit.remove()
   }
  }
 }
 if(ids.length)try{localStorage.setItem(storage,JSON.stringify([...seen,...ids]))}catch{}
}
function start(){
 if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js').catch(()=>{})
 if(Object.hasOwn(labels,localStorage.strategy50))key=localStorage.strategy50
 $('refresh').onclick=refresh
 const bell=$('alerts')
 if(window.Notification&&navigator.serviceWorker){
  bell.hidden=false
  bell.setAttribute('aria-pressed',!!localStorage.alerts2&&Notification.permission==='granted')
  bell.onclick=async()=>{
   if(bell.getAttribute('aria-pressed')==='true')localStorage.removeItem('alerts2')
   else if(await Notification.requestPermission()==='granted'){localStorage.alerts2='1';localStorage.last50=trial?.audit.n||0}
   else{localStorage.removeItem('alerts2');alert('Powiadomienia są zablokowane w przeglądarce.')}
   bell.setAttribute('aria-pressed',!!localStorage.alerts2)
  }
 }
 $('content').onchange=e=>{if(e.target.id==='sport'){sport=e.target.value;render()}}
 $('content').onclick=e=>{
  const b=e.target.closest('button')
  if(!b)return
  if(b.dataset.filter)closed=b.dataset.filter==='closed'
  if(b.dataset.key){closed=false;choose(b.dataset.key);document.querySelector('.modes [aria-pressed=true]').focus({preventScroll:true});return}
  render()
 }
 try{localStorage.removeItem('forma-last-35');trial=JSON.parse(localStorage.cache50);render()}catch{trial=null}
 refresh()
 setInterval(tick,1000)
 setInterval(()=>{if(!document.hidden)refresh()},60000)
 document.addEventListener('visibilitychange',()=>{if(document.hidden)onEntry=true;else{tick();refresh()}})
}
if(typeof document!=='undefined')start()
