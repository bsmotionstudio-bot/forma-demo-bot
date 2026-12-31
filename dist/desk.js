let robot=null,problem='',view=0,period=0,newsTab=0
const all=()=>robot?.bets||[],openB=b=>b.ret==null,paid=b=>!openB(b),sumB=(bs,f)=>bs.reduce((s,b)=>s+f(b),0),cost=b=>b.stake,net=b=>b.ret-b.stake,possible=b=>Math.round(b.stake*b.od),cashB=()=>(robot?.initial||100000)+sumB(all(),b=>(b.ret||0)-b.stake),gain=n=>(n>0?'+':'')+fmt(n)
const when=s=>new Date(s).toLocaleString('pl-PL',{timeZone:'Europe/Warsaw',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})
function setView(i){view=i;render()}
function setPeriod(i){period=i;render()}
function setNews(i){newsTab=i;render()}
function extraB(m){
 if(!m?.score)return ''
 return '<details><summary>Prognozy bramkowe</summary>'+line('Powyżej 2,5 gola',pc(m.over))+line('Obie strzelą',pc(m.both))+line('Najczęstszy wynik modelu',esc(m.score)+' · '+pc(m.exact))+'</details>'
}
let shelf=localStorage.getItem('forma-layout')==='grid'
function layoutSwitch(){
 return '<div class="tabs layoutSwitch" role="group" aria-label="Układ kart">'+['☰ Lista','▦ Siatka'].map((x,i)=>'<button aria-pressed="'+(shelf===!!i)+'" class="'+(shelf===!!i?'on':'')+'" onclick="setShelf('+i+')">'+x+'</button>').join('')+'</div>'
}
function setShelf(i){
 shelf=!!i
 try{localStorage.setItem('forma-layout',shelf?'grid':'list')}catch{}
 document.querySelectorAll('.deck,.pickBoard').forEach(el=>el.classList.toggle('shelf',shelf))
 document.querySelectorAll('.layoutSwitch').forEach(el=>el.outerHTML=layoutSwitch())
}
function deck(content,kind=''){
 if(!content)return ''
 return '<div class="deck '+kind+(shelf?' shelf':'')+'">'+content+'</div>'
}
function outcome(b){
 return !paid(b)||b.ret===b.stake?'':b.ret>b.stake?' hit':' miss'
}
function legTone(l){
 return l.actual==null?'':l.actual===l.side?' hit':' miss'
}
function settlementOrder(){
 return all().filter(paid).sort((a,b)=>a.closed.localeCompare(b.closed))
}
let chartSelection=null
function markSlip(el,i){
 const panel=el.closest?.('.historyPanel')
 if(!panel)return
 const active=i?panel.querySelector('[data-point="'+i+'"]'):null
 panel.classList.toggle('hasFocusSlip',!!active)
 for(const card of panel.querySelectorAll('[data-point]'))card.classList.toggle('focusSlip',card===active)
 const b=i?settlementOrder()[i-1]:null
 chartSelection=b?winKey(b):null
 const preview=panel.querySelector('.slipPreview')
 preview.innerHTML=b?'<div class="between"><b>Kupon '+i+' · '+esc(b.closed)+'</b><button class="link" onclick="markSlip(this,0)">Zamknij</button></div>'+ticket(b):''
}
function chartRead(el,event){
 const svg=el.querySelector('svg'),r=svg.getBoundingClientRect()
 const pts=JSON.parse(el.dataset.values),last=pts.length-1
 let i=Number(el.getAttribute('aria-valuenow'))
 if(Number.isInteger(event.point))i=event.point
 else if(event.key){
  if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','Home','End'].includes(event.key))return
  event.preventDefault()
  i=event.key==='Home'?0:event.key==='End'?last:i+(['ArrowRight','ArrowUp'].includes(event.key)?1:-1)
 }else i=Math.round(((event.clientX-r.left)/r.width*480-10)*last/460)
 i=Math.min(last,Math.max(0,i))
 if(el.getAttribute('data-preview')!==String(i)||!chartSelection)markSlip(el,i)
 el.setAttribute('data-preview',i)
 const point=svg.querySelector('polyline').points.getItem(i)
 const dot=svg.querySelector('circle')
 dot.setAttribute('cx',point.x);dot.setAttribute('cy',point.y)
 const label=(i?'Kupon '+i:'Start')+' · '+fmt(pts[i])+(i?' ('+gain(pts[i]-pts[i-1])+')':'')
 el.querySelector('output').textContent=label
 el.setAttribute('aria-valuenow',i);el.setAttribute('aria-valuetext',label)
}
function balanceChart(pts,xy){
 const i=pts.length-1
 return '<div class="balanceChart" tabindex="0" role="slider" aria-label="Kapitał po rozliczeniach" aria-valuemin="0" aria-valuemax="'+i+'" aria-valuenow="'+i+'" aria-valuetext="'+fmt(pts[i])+'" data-values="'+JSON.stringify(pts)+'" onpointerdown="chartRead(this,event)" onpointermove="chartRead(this,event)" onkeydown="if(event.key===&quot;Escape&quot;)markSlip(this,0);else chartRead(this,event)"><output>Kupon '+i+' · '+fmt(pts[i])+' ('+gain(pts[i]-pts[i-1])+')</output><svg viewBox="0 0 480 105" preserveAspectRatio="none" width="100%" aria-hidden="true"><polyline stroke="var(--accent)" stroke-width="2" fill="none" points="'+xy+'"/><circle cx="470" cy="'+xy.split(' ').pop().split(',')[1]+'" r="4" fill="var(--accent)" stroke="var(--bg)" stroke-width="2"/></svg><small>Wskaż punkt, aby zobaczyć kupon poniżej.</small></div>'
}
function performanceB(){
 let z=(robot?.forecasts||[]).filter(f=>f.actual!=null),w=z.filter(f=>f.side===f.actual).length
 let pts=[(robot?.initial||100000)]
 for(let b of settlementOrder())pts.push(pts.at(-1)+net(b))
 let lo=Math.min(...pts),hi=Math.max(...pts)
 let xy=pts.map((v,i)=>[10+460*i/Math.max(1,pts.length-1),90-80*(v-lo)/Math.max(1,hi-lo)].join(',')).join(' ')
 return '<h2>Wyniki prognoz przedmeczowych</h2>'+line('Trafione / rozliczone',w+' / '+z.length)+line('Trafność 1X2',z.length?pc(w/z.length):'—')+'<h2>Kapitał po rozliczeniach</h2>'+line('Start → teraz',fmt((robot?.initial||100000))+' → '+fmt(pts.at(-1)))+'<div class="historyPanel">'+(pts.length>1?balanceChart(pts,xy):'<p>Wykres pojawi się po pierwszym rozliczeniu.</p>')+'<div class="slipPreview"></div><h2>Dzisiejsze kupony</h2>'+layoutSwitch()+dailyBoard(true)+'</div>'
}
const comparisonNames={p:'Poisson',elo:'Elo',dc:'Dixon-Coles',calibrated:'Poisson po kalibracji'}
function compareModels(r){
 if(!r.elo)return ''
 return '<h3>Modele 1X2</h3><small>Trafność · Brier · strata logarytmiczna</small>'+
 Object.entries(comparisonNames).map(([k,name])=>line(name,pc(r[k].hits/r.n)+' · '+Number(r[k].brier).toFixed(4)+' · '+Number(r[k].logLoss).toFixed(4))).join('')+
 '<p>Niższe wartości obu miar błędu są lepsze. Modele porównawcze nie zmieniają kuponów.</p>'
}
function reviewPanel(){
 const r=robot?.review
 if(!r)return ''
 const names={pre:'Przed meczem',live:'Pierwszy zapis LIVE',leading:'LIVE · typ na prowadzącą drużynę',draw:'Prognozowany remis przed meczem',early:'LIVE przed 45′',late:'LIVE od 45′',ticket:'Typy na kuponach',high:'Typy na kuponach ≥ 70%',skipped:'Prognozy bez kuponu'}
 const groups=Object.entries(names).map(([k,label])=>{
  const g=r.groups[k]
  if(!g)return ''
  return '<p><b>'+label+'</b><br>Błędy '+Number(g.miss)+' / '+Number(g.n)+' · trafność '+pc(1-g.miss/g.n)+' · średnia prognoza '+pc(g.confidence)+'</p>'
 }).join('')
 return '<details><summary>Analiza decyzji · 1.1</summary><small>Ostatnie 30 dni · liczymy mecze, także w AKO. Kategorie mogą się pokrywać.</small>'+
 (groups||'<p>Czekamy na rozliczenia.</p>')+
 '<h3>Przed meczem a LIVE</h3>'+line('Porównane mecze',Number(r.pairs))+line('Niższy / wyższy błąd Brier LIVE',Number(r.better)+' / '+Number(r.worse))+
 '<small>LIVE zna już przebieg meczu. Mała próba nie wystarcza do oceny stałej tendencji.</small>'+
 (r.conflicts?line('Pominięte sprzeczne wyniki',Number(r.conflicts)):'')+
 '<h3>Ostatnie rozliczone mecze</h3>'+r.details.map(x=>{
  const choice=i=>['1','X','2'][i]
  const row=(title,z)=>z?line(title,choice(z.side)+' · '+pc(z.prob)+(z.side===x.actual?' ✓':' ✕')):''
  return '<details data-match="review-'+esc(JSON.stringify([x.date,x.home,x.away]))+'"><summary>'+esc(x.home+' – '+x.away)+'</summary><small>'+esc(x.date)+' · wynik 1X2: '+choice(x.actual)+'</small>'+
   row('Przed meczem',x.pre)+row('LIVE '+Number(x.live?.minute)+'′',x.live)+row('Kupon demo',x.pick)+
   (x.notes||[]).map(n=>'<small>'+esc(n)+'</small>').join('')+'<p>'+esc(x.reason||(x.pick?'Brak zapisanego uzasadnienia':'Bez kuponu · brak zapisanego powodu'))+'</p></details>'
 }).join('')+'</details>'
}
function intelligence(){
 const r=robot?.intelligence
 if(!r)return ''
 function scores(title,x){
  const pair=k=>[x.base[k],x.ensemble[k]].map(v=>Number(v).toFixed(5).replace('.',',')).join(' / ')
  return '<h3>'+title+' · '+Number(x.n)+'</h3>'+(x.n?
   '<small>Poisson / FORMA 1.0</small>'+line('Brier',pair('brier'))+line('Strata logarytmiczna',pair('logLoss'))+
   line('Trafność',pc(x.base.hits/x.n)+' / '+pc(x.ensemble.hits/x.n)):'<p>Czekamy na pierwsze rozliczenia.</p>')
 }
 return '<div class="reading"><small>FORMA 1.0 · Inteligencja</small><b>'+(r.active?'Model łączony aktywny':'Model łączony w obserwacji')+'</b>'+
 '<small>Nowe rozliczone prognozy: '+Number(r.forward.n)+' / '+Number(r.minimum)+'</small>'+
 '<progress style="width:100%;accent-color:var(--accent)" max="'+Number(r.minimum)+'" value="'+Math.min(r.minimum,r.forward.n)+'"></progress>'+
 '<details><summary>Porównanie i zasady wyboru</summary>'+scores('Sezon 2025/26',r.history)+scores('Nowe mecze',r.forward)+
 '<p>Niższe wartości obu błędów są lepsze. Po co najmniej 100 nowych meczach model musi wyprzedzać Poissona w obu testach. W razie utraty przewagi kolejne typy wracają do Poissona.</p>'+
 '<small>Wagi przedmeczowe · Elo 40%, korekta błędów 20%, Poisson 15%, kalibracja 15%, Dixon-Coles 10%. LIVE oceniane osobno.</small></details></div>'
}
function learningReport(){
 const r=robot?.learning
 if(!r)return ''
 const number=n=>Number(n).toLocaleString('pl-PL',{maximumFractionDigits:5})
 const test=(label,x)=>'<h3>'+label+'</h3>'+(x?
 line('Mecze',number(x.n))+line('Brier · model podstawowy',number(x.base))+line('Brier · po korekcie',number(x.candidate)):
 '<small>Oczekiwanie na rozliczenie nowych prognoz.</small>')
 const errors=(title,x)=>'<h3>'+title+'</h3>'+line('Rozliczone prognozy',number(x.n))+line('Błędne typy',number(x.misses))+line('W tym z oceną ≥ 70%',number(x.confidentMisses))
 return '<details><summary>Uczenie na błędach · 0.9.4</summary><p>Korekta prawdopodobieństw działa testowo. Nie zmienia kuponów. Niższy wynik Brier jest lepszy.</p>'+
 test('Test na sezonie 2025/26',r.holdout)+errors('Bieżące prognozy przedmeczowe',r.pre)+test('Nowe prognozy po aktualizacji',r.forward.pre)+
 errors('LIVE · pierwszy odczyt na mecz',r.live)+(r.live.n<r.minLive?'<p>Do rozpoczęcia kalibracji LIVE brakuje '+Number(r.minLive-r.live.n)+' rozliczonych spotkań.</p>':test('Test LIVE',r.forward.in))+'</details>'
}
function historicalReport(){
 const r=robot?.backtest
 if(!r?.n)return ''
 const rate=x=>pc(x.p.hits/x.n)
 const score=x=>Number(x.brier).toFixed(4).replace('.',',')
 const group=(title,rows)=>'<details><summary>'+title+'</summary>'+Object.entries(rows).map(([k,x])=>line(esc(divisions[k]||k),rate(x)+' · '+Number(x.n)+' meczów')).join('')+'</details>'
 return '<details><summary>Testy historyczne · 0.9.2</summary><p>Prognozy 1X2 przed meczem · 2020/21–2025/26</p>'+
 line('Zestawy liga / sezon',Number(r.available)+' / '+Number(r.expected))+line('Ocenione mecze',Number(r.n).toLocaleString('pl-PL'))+
 line('Pominięte na początku sezonu',Number(r.matches)-Number(r.n))+
 line('Trafność FORMY',rate(r))+line('Trafność punktu odniesienia',pc(r.baseline.hits/r.n))+
 line('Brier · FORMA',score(r.p))+line('Brier · punkt odniesienia',score(r.baseline))+
 '<p>Niższy wynik Brier oznacza lepsze prognozy prawdopodobieństwa. Punktem odniesienia jest rozkład wyników ligi z wcześniejszych dni sezonu. Wymagamy 8 wcześniejszych spotkań każdej drużyny.</p>'+
 compareModels(r)+group('Trafność według lig',r.leagues)+group('Trafność według sezonów',r.seasons)+'<p>Test nie obejmuje LIVE, kursów ani zysku z kuponów.</p></details>'
}
function reportsB(){
 let start=i=>new Date(Date.parse(day())-i*86400000).toISOString().slice(0,10)
 function statsB(lo,hi){
 let a=all().filter(b=>b.date>=lo&&b.date<=hi),z=all().filter(b=>paid(b)&&b.closed>=lo&&b.closed<=hi)
 let turnover=sumB(z,cost),w=z.filter(b=>b.ret>0).length,singles=z.filter(b=>!b.legs)
 return '<div class="duo">'+tile('Postawiono · '+a.length,fmt(sumB(a,cost)))+tile('Zysk / strata',gain(sumB(z,net)))+tile('Trafione / rozliczone',w+' / '+z.length)+tile('Zwrot ze stawek (ROI)',turnover?pc(sumB(z,net)/turnover):'—')+'</div><details><summary>Dokładność modelu</summary>'+line('Brier 1X2 · niżej znaczy lepiej',singles.length?(sumB(singles,b=>sumB(b.p.map((p,i)=>(p-Number(i===b.actual))**2),x=>x))/singles.length).toFixed(3):'—')+'</details>'
 }
 if(!robot)return statusText()
 let daily=''
 for(let i=0;i<7;i++){
 let d=start(i);if(robot.started&&d<robot.started.slice(0,10))continue;let a=all().filter(b=>b.date<=d),ending=(robot?.initial||100000)+sumB(a,b=>(b.closed<=d?b.ret:0)-b.stake)
 daily+='<details><summary>'+d+'　·　wolne '+fmt(ending)+'</summary>'+statsB(d,d)+'</details>'
 }
 return addedSports.map(sportStats).join('')+csStats()+comparison34()+lab3(true)+daily2()+reviewPanel()+intelligence()+learningReport()+historicalReport()+performanceB()+(robot.memory?'<details><summary>Pamięć FORMY · 1.1</summary><small>'+esc(robot.memory.day)+' · zapisujemy zmiany analiz, także bez kuponu.</small>'+line('Zapisane decyzje',Number(robot.memory.decisions))+line('W tym LIVE',Number(robot.memory.live))+line('Bez nowego kuponu',Number(robot.memory.skipped))+'</details>':'')+(robot.week?'<h2>Stan po 7 dniach</h2>'+line('Dostępne',fmt(robot.week.available))+line('Otwarte stawki',fmt(robot.week.pending)):'')+'<div class="tabs">'+buttons(['Dzisiaj','7 dni','Cały okres'],period,'setPeriod')+'</div>'+statsB([day(),start(6),''][period],day())+(period===1?'<h2>Poprzednie 7 dni</h2>'+statsB(start(13),start(7)):'')+'<p>Wynik według dnia rozliczenia. Stawki według dnia zapisu. Czas polski.</p><h2>Dzienne zestawienia</h2>'+daily+'<details><summary>Test na danych historycznych</summary>'+audit()+'</details>'
}
const divisions={"en.5":"National League","sc.2":"Scottish Championship","sc.3":"Scottish League One","sc.4":"Scottish League Two","at.1":"Bundesliga Austrii","ch.1":"Super League Szwajcarii","dk.1":"Superliga Danii","us.1":"MLS","br.1":"Brasileirão","mx.1":"Liga MX","ar.1":"Liga Argentyny","de.2":"2. Bundesliga","es.2":"Segunda División","fr.2":"Ligue 2","it.2":"Serie B","en.3":"League One","en.4":"League Two","sc.1":"Scottish Premiership","be.1":"Pro League","tr.1":"Süper Lig","gr.1":"Super League Grecji",'en.1':'🏴󠁧󠁢󠁥󠁮󠁧󠁿 Premier League','en.2':'🏴󠁧󠁢󠁥󠁮󠁧󠁿 Championship','de.1':'🇩🇪 Bundesliga','es.1':'🇪🇸 La Liga','fr.1':'🇫🇷 Ligue 1','it.1':'🇮🇹 Serie A','pt.1':'🇵🇹 Liga Portugal','nl.1':'🇳🇱 Eredivisie'}
const icons=['M3 10 12 3l9 7v11h-6v-7H9v7H3Z','M12 2a10 10 0 1 1 0 20 10 10 0 1 1 0-20M12 7l5 4-2 5H9l-2-5zM12 7V2M7 11 3 9m14 2 4-2M9 16l-3 4m9-4 3 4','M3 5h18v5a2 2 0 0 0 0 4v5H3v-5a2 2 0 0 0 0-4zM15 5v3m0 3v2m0 3v3','M4 20V10m8 10V4m8 16v-7']
let filter=0,kind=0,busy=false
const todayEvents=()=>robot?.updated?.slice(0,10)===day()?robot.events||[]:[]
const dateNext=()=>new Date(Date.parse(day())+86400000).toISOString().slice(0,10)
const titleRow=(a,b,i)=>'<div class="between"><h2>'+a+'</h2><button class="link" onclick="go('+i+')">'+b+' →</button></div>'
let checked='',scoreIssue=false,scores=new Map(),requestId=0
const scoreKey=l=>JSON.stringify([l.fixture||l.kick.slice(0,10),l.league,l.home,l.away])
const espnCodes={"en.5":"eng.5","sc.2":"sco.2","sc.3":"sco.3","sc.4":"sco.4","at.1":"aut.1","ch.1":"sui.1","dk.1":"den.1","us.1":"usa.1","br.1":"bra.1","mx.1":"mex.1","ar.1":"arg.1","de.2":"ger.2","es.2":"esp.2","fr.2":"fra.2","it.2":"ita.2","en.3":"eng.3","en.4":"eng.4","sc.1":"sco.1","be.1":"bel.1","tr.1":"tur.1","gr.1":"gre.1",'de.1':'ger.1','en.1':'eng.1','en.2':'eng.2','es.1':'esp.1','fr.1':'fra.1','it.1':'ita.1','nl.1':'ned.1','pt.1':'por.1'}
async function readScores(){
 const date=day(),now=new Date().toLocaleTimeString('pl-PL',{timeZone:'Europe/Warsaw',hour:'2-digit',minute:'2-digit'})
 const legs=all().flatMap(b=>b.legs||[b]).filter(l=>!l.result&&l.fixture===date&&l.kick.slice(11,16)<=now&&espnCodes[l.league])
 const next=new Map()
 await Promise.all([...new Set(legs.map(l=>l.league))].map(async league=>{
  try{
   const url='https://site.api.espn.com/apis/site/v2/sports/soccer/'+espnCodes[league]+'/scoreboard?dates='+date.replaceAll('-','')
   const res=await fetch(url,{cache:'no-store',signal:AbortSignal.timeout(10000)})
   if(!res.ok)return
   const data=await res.json()
   for(const event of data.events){
    const c=event.competitions[0],home=c.competitors.find(x=>x.homeAway==='home'),away=c.competitors.find(x=>x.homeAway==='away')
    const l=legs.find(x=>x.league===league&&x.home===home.team.displayName&&x.away===away.team.displayName)
    if(!l||!/^\d+$/.test(home.score)||!/^\d+$/.test(away.score))continue
    const t=c.status.type
    const final=t.state==='post'&&t.completed!==false&&(['STATUS_FINAL','STATUS_FULL_TIME'].includes(t.name)||(t.completed===true&&t.shortDetail==='FT'&&t.description==='Full Time'))
    if(!final&&(c.status.type.state!=='in'||!Number.isFinite(c.status.clock)))continue
    next.set(scoreKey(l),{state:final?'post':'in',score:[Number(home.score),Number(away.score)],minute:Math.floor(c.status.clock/60)})
   }
  }catch{}
 }))
 return {next,issue:next.size<legs.length}
}
function statusText(){
 const stale=robot&&Date.now()-Date.parse(robot.updated)>600000
 const msg=busy?'Odświeżanie…':problem?(robot?'Ostatnia zapisana kopia':'Dziennik niedostępny'):checked?'Sprawdzono '+checked:'Pobieranie…'
 const info=robot?'<small>'+(stale?'Dziennik opóźniony':'Dziennik')+' · '+esc(when(robot.updated))+(scoreIssue?' · Część wyników czeka na potwierdzenie':'')+'</small>':''
 return '<div class="between status"><div role="status"><span class="'+(problem||stale||scoreIssue?'amber':'')+'">'+msg+'</span><br>'+info+'</div><button style="min-height:44px" aria-label="Odśwież dane" onclick="pull(true)">'+(busy?'↻ Pobieram…':'↻ Odśwież')+'</button></div>'
}
function paintStatus(){
 for(const el of document.querySelectorAll?.('.status')||[])el.outerHTML=statusText()
}
let winEntry=true
function winKey(b){
 return JSON.stringify([b.at,(b.legs||[b]).map(l=>[l.fixture,l.league,l.home,l.away,l.side])])
}
function showDemoWins(){
 if(!winEntry||document.hidden||!document.body||!robot||problem||document.querySelector?.('#demoWin'))return
 const storageKey='forma-wins-v1'
 let seen
 try{seen=new Set(JSON.parse(localStorage.getItem(storageKey)||'[]'))}catch{return}
 const wins=all().filter(b=>Number.isInteger(b.ret)&&b.ret>b.stake&&!seen.has(winKey(b)))
 if(!wins.length){
  if(Date.now()-Date.parse(robot.updated)<600000)winEntry=false
  return
 }
 const box=document.createElement('dialog')
 if(!box.showModal)return
 box.id='demoWin'
 box.setAttribute('aria-labelledby','winTitle')
 box.style.cssText='width:min(90vw,390px);max-height:88dvh;border:1px solid #65dbab;border-radius:26px;padding:0;background:#102821;color:#f5fff9;text-align:center;box-shadow:0 20px 90px #0009;overflow:auto'
 box.innerHTML='<style>#demoWin::backdrop{background:#04120fd9;backdrop-filter:blur(5px)}#demoWin small{color:#c2dcd3}</style>'+
 '<div style="background:radial-gradient(ellipse at 50% 0%,#236950,transparent 70%);padding:26px 20px 22px;position:relative;overflow:hidden">'+
 '<small>FORMA · PORTFEL DEMO</small><div aria-hidden="true" style="font-size:58px;margin:12px auto 2px">🏆</div>'+
 '<h2 id="winTitle" style="font-size:25px;margin:0 0 16px">'+(wins.length===1?'Wygrany kupon!':'Wygrane kupony: '+wins.length)+'</h2>'+
 '<small>Zysk w symulacji</small><strong style="display:block;color:#9af7bf;font-size:clamp(26px,8vw,38px)">'+gain(sumB(wins,net))+'</strong>'+
 '<div style="max-height:26dvh;overflow:auto;margin:16px 0">'+wins.map(b=>'<div style="border-top:1px solid #ffffff30;padding:10px 0"><b>'+esc((b.legs||[b]).map(l=>l.home+' – '+l.away).join(' • '))+'</b><br><small>Stawka '+fmt(b.stake)+' · Zwrot '+fmt(b.ret)+'</small></div>').join('')+'</div>'+
 '<button autofocus style="width:100%;min-height:48px;background:#a0f4c2;color:#10352b;border-radius:14px">Zamknij</button></div>'
 box.querySelector('button').onclick=()=>box.close()
 box.onclose=()=>box.remove()
 document.body.append(box)
 box.showModal()
 winEntry=false
 try{localStorage.setItem(storageKey,JSON.stringify([...seen,...wins.map(winKey)]))}catch{}
 if(!box.animate||matchMedia('(prefers-reduced-motion: reduce)').matches)return
 box.animate([{opacity:0,transform:'translateY(24px) scale(.9)'},{opacity:1,transform:'none'}],{duration:380,easing:'ease-out'})
 box.querySelector('[aria-hidden]').animate([{transform:'scale(.4) rotate(-16deg)'},{transform:'scale(1.14) rotate(6deg)'},{transform:'none'}],{duration:650})
 for(let i=0;i<54;i++){
  const bit=document.createElement('i'),x=Math.random()*100
  bit.style.cssText='position:absolute;pointer-events:none;top:-16px;left:'+x+'%;width:7px;height:12px;border-radius:2px;background:'+['#ffda79','#86ffbc','#fb9daa','#86ccff'][i%4]
  box.querySelector('div').append(bit)
  bit.animate([{transform:'translateY(0)'},{transform:'translate('+((Math.random()-.5)*140)+'px,540px) rotate(540deg)',opacity:0}],{duration:1400+Math.random()*1100,delay:Math.random()*550,easing:'ease-in'}).onfinish=()=>bit.remove()
 }
}
let lastBackup=0
async function pull(manual=false){
 if(busy)return
 const id=++requestId
 const previous=robot,oldProblem=problem
 busy=true
 paintStatus()
 function applyScores(result){
  if(id!==requestId)return
  const changed=JSON.stringify([...scores])!==JSON.stringify([...result.next])
  scores=result.next
  scoreIssue=result.issue
  if(changed)refreshView(true)
 }
 const safeScores=()=>readScores().catch(()=>({next:scores,issue:true}))
 const scoreTask=robot?safeScores().then(applyScores):null
 try{
 async function readLedger(url,raw=false){
 let r=await fetch(url+'?v='+(manual?Date.now():Math.floor(Date.now()/15000)),{headers:raw?{Accept:'application/vnd.github.raw+json'}:{},cache:'no-store',signal:AbortSignal.timeout(10000)})
 if(!r.ok)throw Error()
 let data=await r.json()
 if(!Array.isArray(data.bets)||!Date.parse(data.updated)||!data.bets.every(b=>Number.isInteger(b.stake)&&Array.isArray(b.p)&&typeof b.kick==='string'))throw Error()
 return data
 }
 let data=await readLedger(window.ledgerURL).catch(()=>null)
 if((!data||Date.now()-Date.parse(data.updated)>600000)&&
    (manual||Date.now()-lastBackup>180000)){
  lastBackup=Date.now()
  const alt=await readLedger('https://api.github.com/repos/bsmotionstudio-bot/forma-demo-bot/contents/ledger.json',true).catch(()=>null)
  if(alt&&(!data||Date.parse(alt.updated)>Date.parse(data.updated)))data=alt
 }
 if(id!==requestId)return
 if(!data)throw Error()
 if(!robot||Date.parse(data.updated)>Date.parse(robot.updated))robot=data
 problem=''
 if(previous!==robot)try{localStorage.setItem('forma-last-35',JSON.stringify(robot))}catch{}
 }catch{if(id!==requestId)return;problem='Nie udało się odświeżyć dziennika.'}
 await scoreTask
 if(id!==requestId)return
 if(!previous||previous.bets.length!==robot?.bets.length)applyScores(await safeScores())
 if(id!==requestId)return
 checked=new Date().toLocaleTimeString('pl-PL',{timeZone:'Europe/Warsaw',hour12:false})
 busy=false
 refreshView(manual||previous!==robot||oldProblem!==problem)
 paintStatus()
 notify2().catch(()=>{})
 notify50().catch(()=>{})
 showDemoWins()
}
try{localStorage.removeItem('forma-last')}catch{}
try{let last=JSON.parse(localStorage.getItem('forma-last-35'));if(last?.bets&&last.updated){robot=last;problem='Ostatnia kopia'}}catch{}
let pendingView=false,lastViewMinute=-1
function refreshView(changed){
 const minute=Math.floor(Date.now()/60000)
 pendingView ||= changed||lastViewMinute!==minute
 if(!pendingView||document.querySelector?.('details[open] > form')||document.activeElement?.matches('input,textarea,select'))return
 pendingView=false
 lastViewMinute=minute
 if(page===9)refreshDetail()
 else render()
}
function refreshDetail(){
 const m=matches[sel],box=$('liveDetail')
 if(!box||!m)return
 const e=todayEvents().find(e=>m.date===day()&&e.league===m.code&&e.ctx?.home===m.h&&e.ctx?.away===m.a)
 box.innerHTML=e?.ctx?.state==='in'?livePanel(e):''
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden){winEntry=true;pull()}})
window.addEventListener('online',()=>{if(!document.hidden)pull()})
setInterval(()=>{if(!document.hidden)pull()},15000)
function expireLive(){
 for(const box of document.querySelectorAll?.('[data-expiry]')||[]){
  if(Date.now()>=Number(box.dataset.expiry)){
   box.textContent='Kurs LIVE wygasł. Czekam na nowy odczyt Betclic.'
   box.removeAttribute('data-expiry')
  }
 }
}
setInterval(()=>{if(!document.hidden)expireLive()},1000)
document.addEventListener('visibilitychange',expireLive)
function freshOdds(e){
 const age=Date.now()-Date.parse(e.quoted),od=e.prices?.Betclic
 return age>=0&&age<(e.ctx?.state==='in'?60000:900000)&&Array.isArray(od)&&od.length===3&&od.every(x=>Number.isFinite(x)&&x>1&&x<1000)
}
function liveStats(e){
 const c=e.ctx,s=c.stats||{}
 const labels={shots:'Strzały',target:'Celne',possession:'Posiadanie (%)',xg:'xG',corners:'Rzuty rożne',red:'Czerwone kartki',yellow:'Żółte kartki',saves:'Obrony',fouls:'Faule',subs:'Zmiany'}
 const rows=obj=>Object.keys(labels).filter(k=>Array.isArray(obj[k])).map(k=>line(labels[k],obj[k].map(v=>Number(v).toLocaleString('pl-PL')).join(' / '))).join('')
 const delta=c.trend?.delta
 const blocked=['Niespójne dane LIVE','Opóźniony odczyt LIVE','Gra przerwana','LIVE poza zakresem minut'].includes(e.reason)
 return (!blocked&&e.pressure?'<div class="reading">Presja LIVE · '+esc([c.home,'wyrównana',c.away][e.pressure.direction])+'<small>Wskaźnik eksperymentalny · '+Math.round(e.pressure.index*100)+' / ±100 · plus dla gospodarzy'+(e.pressure.against?' · przewaga po stronie przegrywających':'')+'</small></div>':'')+(blocked?'<p class="amber">'+esc(e.reason)+' · bez nowej symulacji</p>':'')+
 (rows(s)?'<details><summary>Statystyki LIVE · ESPN</summary><small>'+esc(c.home)+' / '+esc(c.away)+'</small>'+rows(s)+
 (delta?'<b>Zmiana od '+Number(c.trend.since)+'′</b>'+rows(delta):'')+
 '<small>Dane pomocnicze. Prognoza uwzględnia formę, czas i wynik.</small></details>':'<small>Brak potwierdzonych statystyk gry.</small>')
}
function livePanel(e){
 const c=e.ctx
 let title='<div class="reading"><b>LIVE · '+Number(c.minute)+'′ · '+esc(c.score.join(':'))+'</b><small>Stan z '+esc(when(c.observed||robot.updated))+' · odczyt okresowy</small>'+liveStats(e)
 if(!freshOdds(e))return title+'<small>Brak świeżych kursów Betclic LIVE.</small></div>'
 const od=e.prices.Betclic,total=od.reduce((s,x)=>s+1/x,0)
 return title+'<div data-expiry="'+(Date.parse(e.quoted)+60000)+'">'+'<small>Betclic · '+esc(when(e.quoted))+' · 90 min + czas doliczony</small>'+
 [c.home,'Remis',c.away].map((n,i)=>line(esc(n),od[i].toFixed(2).replace('.',',')+' · '+pc(1/od[i]/total)+(e.metrics?.liveEdge?' · '+(e.metrics.liveEdge[i]>0?'+':'')+(100*e.metrics.liveEdge[i]).toFixed(1).replace('.',',')+' p.p.':''))).join('')+
 '<small>Procenty z kursów po odjęciu marży. Różnica w p.p. to prognoza modelu minus szansa z kursu.</small></div></div>'
}
function pickLabel(l){
 return esc(['1 · Wygra '+l.home,'X · Remis','2 · Wygra '+l.away][l.side])
}
function ticket(b){
 let done=paid(b), won=done&&b.ret>b.stake
 return '<section class="ticket'+outcome(b)+(b.legs?' combo':'')+'" ><div class="between"><b>'+(b.legs?'AKO · '+b.legs.length+' mecze':'Pojedynczy')+'</b><span class="pill '+(done?won?'green':b.ret===b.stake?'':'red':'amber')+'">'+(done?won?'Wygrany':b.ret===b.stake?'Zwrot':'Przegrany':'Otwarty')+'</span></div>'+
 '<small>Wynik po 90 minutach + czas doliczony</small>'+
 '<div class="slipMatches">'+(b.legs||[b]).slice().sort((a,b)=>a.kick.localeCompare(b.kick)).map(l=>'<div class="leg'+legTone(l)+'"><small>'+esc(l.kick.slice(5,10).split('-').reverse().join('.')+' · '+l.kick.slice(11,16))+'</small><div><small>'+esc(divisions[l.league]||'Piłka nożna')+'</small><b>'+esc(l.home+' – '+l.away)+'</b><small style="color:var(--tone,var(--accent));font-weight:650">Typ '+pickLabel(l)+(l.result?' · '+esc(l.result)+(l.side===l.actual?' ✓':' ✕'):'')+'</small></div><b>'+Number(l.od).toFixed(2).replace('.',',')+'</b></div>').join('')+
 '</div>'+slipTotal(b)+'<div class="'+(b.legs?'duo':'grid')+'">'+tile('Stawka',fmt(b.stake))+(b.legs?'':tile('Kurs',Number(b.od).toLocaleString('pl-PL',{maximumFractionDigits:5})))+tile(done?'Zwrot':'Możliwy zwrot',fmt(done?b.ret:possible(b)))+'</div><small>'+esc(b.book||'STS')+(b.category?' · '+esc(b.category):b.control?' · Kontrolny':'')+' · '+esc(when(b.at))+'</small></section>'
}
function slipTotal(b){
 const price=x=>Number(x).toLocaleString('pl-PL',{minimumFractionDigits:2,maximumFractionDigits:6})
 if(!b.legs)return ''
 return '<div style="border-top:1px solid var(--line);padding:12px 0"><div class="between"><b>Łączny kurs AKO</b><strong style="color:var(--tone,var(--accent))">'+price(b.od)+'</strong></div><small>'+b.legs.map(l=>price(l.od)).join(' × ')+' = '+price(b.od)+'</small></div>'
}
function dailyBoard(stats=false){
 const order=stats?settlementOrder():[]
 const today=day(),events=todayEvents(),now=new Date().toLocaleTimeString('pl-PL',{timeZone:'Europe/Warsaw',hour:'2-digit',minute:'2-digit'})
 const groups=[[],[],[],[]]
 for(const b of all()){
  const legs=b.legs||[b],rows=[]
  if(!legs.some(l=>(l.fixture||l.kick.slice(0,10))===today))continue
  for(const l of legs){

  const e=events.find(x=>x.league===l.league&&x.ctx?.home===l.home&&x.ctx?.away===l.away)
  const fresh=!l.result&&scores.get(scoreKey(l))
  const c=fresh||e?.ctx,start=l.kick.slice(11,16),playing=c?.state==='in'&&Array.isArray(c.score)
  const group=l.result||c?.state==="post"?3:playing?0:start>now?1:2
  const label=[(c?.minute??'')+'′'+(fresh?' · ESPN':' · zapis'),'Start','Brak wyniku','Koniec'][group]
  const score=l.result||((playing||c?.state==='post')?c.score.join(':'):start)
  const at=new Date(l.at||b.at).toLocaleTimeString('pl-PL',{timeZone:'Europe/Warsaw',hour:'2-digit',minute:'2-digit'})
  const result=l.actual==null?'':l.actual===l.side?' · Trafiony':' · Nietrafiony'
  const source=l.book||b.book||'Demo'
  const tag=source.includes('modelowy')?'Kurs modelowy':source
  const html='<article class="pickRow'+legTone(l)+'"><div class="pickTeams"><b>'+esc(l.home)+'</b><b>'+esc(l.away)+'</b></div>'+
   '<div class="pickScore '+(group===0?'green':'')+'"><strong>'+esc(score)+'</strong><small>'+esc(label)+'</small></div>'+
   '<div class="pickChoice"><span>'+pickLabel(l)+'</span><b>× '+Number(l.od).toFixed(2).replace('.',',')+'</b></div>'+
   '<small class="pickMeta">Zapis o '+esc(at)+' · '+esc(tag)+(b.category?' · '+esc(b.category):b.control?' · Kontrolny':'')+ (b.legs?'':' · Singiel')+result+'</small></article>'
  rows.push({start,html,group})
  }
  rows.sort((a,b)=>a.start.localeCompare(b.start))
  const current=rows.find(x=>x.group===0)||rows.find(x=>x.group===2)||rows.find(x=>x.group===1)||rows[0]
  const header=b.legs?'<div class="between" style="padding-top:14px"><b>AKO · '+legs.length+' mecze</b><small>Stawka demo '+fmt(b.stake)+'</small></div>':''
  const point=order.indexOf(b)+1
  const info=stats?'<div class="slipCaption"><b>'+(point?'Kupon '+point:'Otwarty')+'</b><strong>'+(point?gain(net(b)):'Stawka '+fmt(b.stake))+'</strong></div>':''
  groups[current.group].push({start:current.start,html:'<section '+(stats?'data-point="'+point+'" ':'')+'class="pickGroup'+outcome(b)+(b.legs?' combo':'')+'">'+info+header+'<div class="slipMatches">'+rows.map(x=>x.html).join('')+'</div>'+slipTotal(b)+'</section>'})
 }
 const stale=!scores.size&&(Date.now()-Date.parse(robot?.updated)>600000||problem)
 return groups.map((items,i)=>items.length?'<h2>'+[stale?'W trakcie przy ostatnim odczycie':'W trakcie','Nadchodzące','Czekamy na wynik','Zakończone'][i]+' <small>('+items.length+')</small></h2>'+deck(items.sort((a,b)=>a.start.localeCompare(b.start)).map(x=>x.html).join('')):'').join('')||'<section>'+(robot?'Brak zapisanych typów na dziś.':problem?'Nie udało się pobrać typów.':'Pobieranie typów…')+'</section>'
}
const addedSports=[
 {id:'nhl',icon:'🏒',title:'Hokej · NHL',short:'NHL',page:13},
 {id:'tennis',icon:'🎾',title:'Tenis · ATP/WTA',short:'Tenis',page:14},
 {id:'dota',icon:'🎮',title:'Dota 2',short:'Dota 2',page:15}
]
function sportLinks(){
 return '<div class="extraLinks">'+addedSports.map(s=>'<button onclick="go('+s.page+')">'+s.icon+' '+s.short+' →</button>').join('')+'</div>'
}
function sportStats(s){
 const x=robot?.[s.id]
 if(!x)return ''
 const paidRows=x.bets.filter(b=>paid(b)&&!b.void)
 const summary=v=>line('Trafione / ocenione',v.hits+' / '+v.count)+line('Trafność',v.count?pc(v.hits/v.count):'—')+line('Błąd Brier · mniej to lepiej',v.count?Number(v.brier).toFixed(3):'—')
 return '<details class="scout"><summary>'+s.icon+' '+s.title+' · wyniki testu</summary><h3>Prognozy bez kuponu</h3>'+summary(x.stats.noBet)+'<h3>Kupony demo</h3>'+summary(x.stats.bet)+line('Wynik netto',gain(sumB(paidRows,net)))+line('Zwrot ze stawek',paidRows.length?pc(sumB(paidRows,net)/sumB(paidRows,cost)):'—')+(x.test?'<h3>Test na wcześniejszych wynikach</h3>'+summary(x.test)+'<small>Tylko dane sprzed dnia meczu. Bez kursów i wirtualnych stawek.</small>':'')+'</details>'
}
function sportScreen(s){
 const x=robot?.[s.id]
 const title='<button onclick="go(1)">← Start</button><h1>'+s.icon+' '+s.title+'</h1>'
 if(!x)return title+'<p>Oczekiwanie na dane z serwera.</p>'
 const dota=s.id==='dota'
 const info=dota?'OpenDota · mapy turniejowe LIVE z rozpoznanymi zespołami. Prognoza formy bez kursu. Liczy się zwycięstwo na mapie, niezależnie od liczby zabójstw.':
 s.id==='nhl'?'ESPN · zwycięzca z dogrywką i rzutami karnymi. Bramkarze są przewidywani, ich udział nie jest pewny.':'ESPN · single ATP i WTA. Krecz lub walkower oznacza zwrot stawki demo.'
 const overview='<section>'+line('Ostatni skan',esc(when(x.updated)))+(Date.now()-Date.parse(x.updated)>900000?'<p>Dane sprzed ponad 15 minut.</p>':'')+(x.errors||[]).map(e=>'<p>'+esc(sourceMessage(e))+'</p>').join('')+
 line('Wyniki w bazie',x.count)+line('Zapisane prognozy',x.predicted)+line('Otwarte kupony',x.bets.filter(openB).length)+line('Stawki w grze',fmt(sumB(x.bets.filter(openB),cost)))+
 '<small>'+info+' Model testowy wykorzystuje Elo i do 10 ostatnich wyników. Do oceny zapisujemy pierwszą prognozę. Zakłady demo rozliczamy według typu zapisanego na kuponie.</small></section>'
 const item=e=>'<details class="scout" data-match="'+esc(e.id)+'"><summary>'+esc(when(e.kick))+' · '+esc(e.teams.join(' – '))+(e.state==='in'?' · LIVE':'')+'</summary><small>'+esc(e.league)+' · '+esc(e.event)+'</small>'+
 line('Decyzja',esc(e.reason))+(e.p?line('Prognoza · '+esc(e.teams[e.side]),pc(e.p[e.side])):'')+
 (e.odds?line('Kursy · '+esc(e.book),e.odds.map(o=>o.toFixed(2)).join(' / ')):'')+
 (e.score?.every(Number.isFinite)?line(dota?'Zabójstwa':'Wynik',e.score.join(' : ')):'')+
 (Number.isFinite(e.lead)?line('Przewaga złota Radiant',e.lead):'')+
 e.teams.map((team,i)=>'<h3>'+esc(team)+'</h3>'+line('Wygrane / spotkania',e.wins[i]+' / '+e.n[i])+(e.goalies?line('Przewidywany bramkarz',esc(e.goalies[i]||'brak danych')):'')+(e.rank?.[i]?line('Pozycja wg źródła',esc(e.rank[i])):'')).join('')+'</details>'
 return title+overview+sportStats(s)+'<h2>'+(dota?'Mapy turniejowe LIVE':'Mecze LIVE i najbliższe 5 dni')+'</h2>'+
 (x.events.map(item).join('')||'<p>Brak spotkań w aktualnym odczycie.</p>')+
 '<h2>Otwarte kupony</h2><div class="betGrid">'+(x.bets.filter(openB).map(b=>betCard(b,s)).join('')||'<small>Brak otwartych kuponów.</small>')+'</div>'+
 '<h2>Ostatnie ocenione prognozy</h2>'+(x.latest.map(f=>'<section><small>'+esc(when(f.settledAt))+'</small><b>'+esc(f.teams.join(' – '))+'</b>'+line('Prognoza · '+esc(f.teams[f.side]),pc(f.p[f.side]))+'<b class="'+(f.actual===f.side?'green':'red')+'">'+(f.actual===f.side?'Trafiona':'Nietrafiona')+' · '+esc(f.teams[f.actual])+'</b></section>').join('')||'<small>Oczekiwanie na potwierdzone wyniki.</small>')
}

const sports=[
 {id:'football',icon:'⚽',title:'Piłka nożna',page:0,rows:()=>[...all(),...db.bets.map(b=>({...b,local:true}))]},
 {id:'cs2',icon:'🎮',title:'E-sport · CS2',page:12,rows:()=>robot?.cs2?.bets||[]},
 {id:'nba',icon:'🏀',title:'Koszykówka · NBA',page:10,rows:()=>robot?.nba?.bets||[]},
 ...addedSports.map(s=>({...s,rows:()=>robot?.[s.id]?.bets||[]}))
]
let sportFilter='all'
function selectSport(id){sportFilter=id;render()}
const warsawDate=s=>new Date(s).toLocaleDateString('sv-SE',{timeZone:'Europe/Warsaw'})
const dateLabel=s=>s.split('-').reverse().join('.')
const settledDay=b=>b.settledAt?warsawDate(b.settledAt):b.closed||b.fixture||b.date||b.kick?.slice(0,10)||''
const recentlyClosed=(b,now)=>paid(b)&&Number.isFinite(Date.parse(b.settledAt))&&now>=Date.parse(b.settledAt)&&now-Date.parse(b.settledAt)<86400000
function betCard(b,sport){
 const done=paid(b),delta=done?net(b):0
 const tone=!done?'pending':delta>0?'wonBet':delta<0?'lostBet':'returned'
 const label=!done?'Otwarty':delta>0?'✓ Wygrany':delta<0?'✕ Przegrany':'Zwrot'
 const legs=b.legs||[b]
 const picks=legs.map(l=>{
  const nba=sport.id!=='football'
  const event=nba?robot?.[sport.id]?.events?.find(e=>e.id===l.id):todayEvents().find(e=>e.league===l.league&&e.home===l.home&&e.away===l.away&&l.fixture===day())?.ctx
  const live=!done&&event?.state==='in'&&event.score
  const name=nba?l.teams.join(' – '):l.name||[l.home,l.away].join(' – ')
  const tip=nba?l.teams[l.side]:[l.home||'1','Remis',l.away||'2'][l.side]
  const score=live?event.score.join(' : '):Array.isArray(l.result)?l.result.join(' : '):l.result
  const start=l.kick?(nba?when(l.kick):l.kick.slice(5,10).split('-').reverse().join('.')+' · '+l.kick.slice(11,16)):l.fixture||l.date
  return '<div class="betLeg"><small>'+esc(start||'')+' · '+esc(nba?(l.league||sport.short||sport.id.toUpperCase()):divisions[l.league]||'Piłka nożna')+'</small><strong>'+esc(name)+'</strong><div>Typ · <b>'+esc(tip)+'</b>'+(score?' <b class="betScore">'+(live?'LIVE ':'')+esc(score)+'</b>':'')+'</div></div>'
 }).join('')
 return '<article class="betCard '+tone+'"><div class="betBar"><b>'+label+'</b><small>'+(b.local?'Ręczny · na urządzeniu':b.legs?'AKO × '+legs.length:b.phase==='in'?'Bot · LIVE':'Bot')+(b.category?' · '+esc(b.category):b.control?' · Kontrolny':'')+'</small></div>'+picks+
 '<div class="betFigures"><div><small>Stawka</small>'+fmt(b.stake)+'</div><div><small>Kurs</small>'+Number(b.od).toLocaleString('pl-PL',{minimumFractionDigits:2,maximumFractionDigits:5})+'</div><div><small>'+(done?'Wynik netto':'Możliwy zwrot')+'</small><b>'+(done?gain(delta):fmt(possible(b)))+'</b></div></div>'+
 '<small>'+(b.at?'Zapis '+esc(when(b.at)):'')+(done?' · Rozliczenie '+esc(b.settledAt?when(b.settledAt):dateLabel(settledDay(b))):'')+'</small>'+
 (sport.id==='cs2'?csSource(b):'')+
 (b.local&&!done?'<button class="link" onclick="go(2)">Rozlicz ręcznie →</button>':'')+'</article>'
}
const screenKey='forma-screen-v1'
let restoringMatch=null,restoreOpen=[]
const panelId=d=>d.dataset.match||d.querySelector('summary')?.textContent
const openPanels=()=>[...document.querySelectorAll?.('main details[open]')||[]].map(panelId).filter(Boolean)
function savePanels(){
 try{sessionStorage.setItem(screenKey+'-open',JSON.stringify({page,ids:openPanels()}))}catch{}
}
function rememberScreen(){
 const match=page===9?(restoringMatch||matches[sel]?.id):null
 const state={page,tab,match,filter,kind,view,period,sportFilter,league,q}
 try{sessionStorage.setItem(screenKey,JSON.stringify(state))}catch{}
}
function restoreScreen(){
 try{
  const s=JSON.parse(sessionStorage.getItem(screenKey))
  if(!s||![0,1,2,3,5,7,8,9,10,11,12,13,14,15,16].includes(s.page))return
  const index=(v,max)=>Number.isInteger(v)&&v>=0&&v<=max?v:0
  page=s.page;filter=index(s.filter,5);view=index(s.view,3);kind=index(s.kind,2);period=index(s.period,2);tab=index(s.tab,5)
  sportFilter=sports.some(x=>x.id===s.sportFilter)?s.sportFilter:'all'
  league=Object.hasOwn(divisions,s.league)?s.league:''
  q=typeof s.q==='string'?s.q:''
  const panels=JSON.parse(sessionStorage.getItem(screenKey+'-open')||'null')
  if(panels?.page===page&&Array.isArray(panels.ids))restoreOpen=panels.ids
  if(page===9){
   restoringMatch=typeof s.match==='string'?s.match:null
   if(!restoringMatch)page=0
   else sel=-1
  }
 }catch{}
}
window.addEventListener('pagehide',()=>{rememberScreen();savePanels()})
document.addEventListener('visibilitychange',()=>{if(document.hidden){rememberScreen();savePanels()}})
const aiSport=k=>sports.find(s=>s.id===k)?.title||k
function aiRow(label,x){
 const warn=x.last20<0
 return '<div class="aiRow">'+line(esc(label),'<span class="'+(x.net<0?'red':x.net>0?'green':'')+'">'+(x.n?gain(x.net):'—')+'</span>')+
 '<small>'+x.wins+' wygr. / '+x.n+' rozl. · '+x.open+' otw. · ROI '+(x.roi==null?'—':x.roi+'%')+' · Obsunięcie '+fmt(x.drawdown)+'</small>'+
 (x.last20!=null?'<div class="'+(warn?'red':'')+'">Ostatnie 20 · '+gain(x.last20)+(warn?' · strata':'')+'</div>':'')+'</div>'
}
function aiPanel(){
 const a=robot?.ai
 const title='<h1>Rozwój AI</h1>'+trialView()
 if(!a||a.error)return title+'<section>'+(a?.error?'Raport niedostępny po ostatnim skanie.':'Oczekiwanie na raport z serwera.')+'</section>'
 const list=(obj,fn)=>Object.entries(obj).map(([k,v])=>fn(k,v)).join('')
 const group=(name,body)=>'<details><summary>'+esc(name)+'</summary>'+ (body||'<p>Brak danych.</p>')+'</details>'
 const show=(obj)=>list(obj,aiRow)
 const late=t=>!t||Date.now()-Date.parse(t)>900000
 const metric=v=>v?'Brier '+v.brier+' · ROI '+(v.roi==null?'—':v.roi+'%')+' · '+v.n+' typów':'—'
 const model=(key,v)=>{
  const [s,phase]=key.split('/')
  return group(aiSport(s)+(phase==='in'?' · LIVE':' · przed meczem')+' · '+v.n,
   line('Aktywna potęga',v.power)+line('Brier na historii',v.current?.brier??'—')+
   (v.candidate?line('Test potęgi '+v.candidate,v.validation+' / 50')+(v.new?'<p>'+metric(v.old)+' → '+metric(v.new)+'</p>':''):
    '<p>'+(v.n<100?'Do wyboru wariantu brakuje '+(100-v.n)+' rozliczonych prognoz.':'Brak aktywnego testu. Kolejna ocena po 50 nowych prognozach.')+'</p>')+
   list(v.alternatives||{},(k,x)=>line('Potęga '+esc(k),metric(x)))+
   ((v.log||[]).slice(-5).reverse().map(l=>'<p>'+when(l.at*1000)+' · '+(l.accepted?'Wdrożono':'Odrzucono')+' '+l.before+' → '+l.test+' · '+l.n+' prób<br>'+metric(l.old)+' → '+metric(l.new)+'<br>'+esc(l.reason||'')+'</p>').join('')||'<small>Brak zakończonych porównań.</small>'))
 }
 const period=(k,v)=>group(k+' · '+(v.total.n?gain(v.total.net):'brak rozliczeń'),aiRow('Łącznie',v.total)+show(v.category)+list(v.sports,(s,x)=>aiRow(aiSport(s),x))+show(v.strategies||{}))
 return title+'<div class="aiView"><small>Symulacja · '+when(a.updated)+' · czas polski</small>'+
 (late(a.updated)?'<p class="red">Ostatni raport ma ponad 15 minut. Dane mogą być nieaktualne.</p>':'')+
 '<section><h2>Wyniki strategii</h2>'+show(a.category)+'<p>Główna wymaga dodatniej szacowanej przewagi. Kontrolna obejmuje próby bez niej. Diagnostyczna NBA obejmuje braki składów lub absencje. Modelowa korzysta z kursu wyliczonego z prognozy. ROI to wynik względem rozliczonych stawek. Obsunięcie mierzy największy spadek od szczytu.</p>'+
 group('Dyscypliny',list(a.s,(k,x)=>aiRow(aiSport(k),x)))+group('Strategie i tryby',show(a.segment))+group('Ligi i turnieje',show(a.competition))+group('Przedziały kursów',show(a.band))+'</section>'+
 '<section><h2>Uczenie i zmiany</h2><p>Potęga 1 zachowuje prognozę, 0,8 zmniejsza pewność, 1,2 ją zwiększa. Niższy wynik Brier oznacza lepszą prognozę. Po 100 wynikach kandydat potrzebuje co najmniej 50 późniejszych prób, poprawy Brier i co najmniej 20 typów z dodatnią przewagą w obu wariantach bez pogorszenia ROI ani wyniku przy stałej stawce.</p>'+list(a.models,model)+'</section>'+
 '<section><h2>Przegląd kuponów</h2><p>Ostatnie rozliczenia i sygnały ryzyka. Same sygnały nie wyjaśniają przyczyny wyniku.</p>'+
 a.recent.map(r=>group(r.name+' · '+gain(r.ret-r.stake),line(esc(r.category),r.end?when(r.end):'Brak daty')+line('Szansa typu',r.prob==null?'—':pc(r.prob))+line('Brier',r.score??'—')+'<p>'+esc(r.risks.join(' · ')||'Bez zarejestrowanych ostrzeżeń')+'</p>')).join('')+'</section>'+
 '<section><h2>Jakość danych</h2>'+list(a.checks,(s,x)=>group(aiSport(s)+' · '+x.total+' spotkań'+(late(x.updated)?' · opóźnienie':'')+((x.errors||[]).length||x.late||x.stale?' · sprawdź':''),
 line('Skan',x.updated?when(x.updated):'—')+line('Bez prognozy / braki historii',x.partial+' / '+x.missing)+line('Bez kursu zewnętrznego',x.noOdds)+line('Nieświeże odczyty',x.stale)+line('Brak wyniku po 6 godz.',x.late)+(x.errors||[]).map(t=>'<p>'+esc(sourceMessage(t))+'</p>').join('')))+
 group('Zmiany kursów przed startem',a.tracks.map(t=>'<div class="aiRow">'+line(esc(t.name),t.first+' → '+t.last)+'<small>'+esc(t.book)+' · '+when(t.at)+' · zakres '+t.min+'–'+t.max+' · zmian '+t.changes+'</small></div>').join(''))+'<small>Od zapisu kuponu do ostatniego odczytu tego samego źródła i typu. Czas odczytu może różnić się od czasu zmiany u dostawcy.</small></section>'+
 '<section><h2>Raporty według rozliczenia</h2>'+(a.undated?'<p>Bez daty · '+a.undated+'</p>':'')+group('Dni',list(a.days,period))+group('Tygodnie',list(a.weeks,period))+'</section></div>'
}

function portfolioPanel(){
 const a=robot?.portfolio
 if(!a)return '<section class="funds"><small>Bilans bota · oczekiwanie na dane</small></section>'
 const tone=a.profit<0?'red':a.profit>0?'green':''
 return '<section class="funds" aria-label="Bilans bota"><div class="fundTitle">Bilans bota · wszystkie dyscypliny</div>'+
 '<div class="fundNumbers"><div><small>Wolne środki</small><strong>'+fmt(a.free)+'</strong></div>'+
 '<div><small>W grze</small><strong>'+fmt(a.held)+'</strong><small>Otwarte kupony · '+a.open+'</small></div>'+
 '<div><small>Wynik od startu</small><strong class="'+tone+'">'+gain(a.profit)+'</strong><small>Rozliczone · '+a.closed+'</small></div></div>'+
 '<div class="fundBase">Start '+fmt(a.initial)+' · Kapitał '+fmt(a.equity)+'</div>'+
 (robot.ai?.category?'<button class="link" onclick="go(16)">Strategie · Rozwój AI →</button>'+Object.entries(robot.ai.category).map(([k,v])=>line(esc(k)+' · '+v.open+' otw.',v.n?gain(v.net):'Brak rozliczeń')).join(''):'')+
 '<details><summary>Jak liczymy bilans?</summary><p>Suma czterech portfeli od jednej wpłaty, łącznie z kursami modelowymi. Wynik to zwroty z rozliczonych kuponów minus ich stawki. Otwarte stawki obniżają tylko wolne środki. Bez kuponów ręcznych i portfeli porównawczych.</p>'+
 line('⚽ Piłka nożna',gain(sumB(all().filter(paid),net)))+line('🏀 NBA',gain(sumB((robot.nba?.bets||[]).filter(paid),net)))+line('🎮 CS2',gain(sumB((robot.cs2?.bets||[]).filter(paid),net)))+addedSports.map(s=>line(s.icon+' '+s.short,gain(sumB((robot[s.id]?.bets||[]).filter(paid),net)))).join('')+
 '<small>Aktualizacja '+esc(when(a.updated))+'</small></details></section>'
}
function sportBoard(historyMode=false){
 const now=Date.now()
 const choices=[{id:'all',title:'Wszystkie'},...sports]
 let html='<div class="betHead"><div><small class="eyebrow">FORMA · DEMO</small><h1>'+(historyMode?'Historia kuponów':'Moje kupony')+'</h1></div><button class="link" onclick="go('+(historyMode?1:2)+')">'+(historyMode?'← Start':'Ręczne typy →')+'</button></div>'+
 '<div class="sportFilters">'+choices.map(s=>'<button aria-pressed="'+(s.id===sportFilter)+'" onclick="selectSport(\''+s.id+'\')">'+(s.icon?s.icon+' ':'')+(s.short?s.short:s.id==='cs2'?'CS2':s.id==='nba'?'NBA':s.title)+'</button>').join('')+'</div>'+statusText()
 if(!historyMode)html+=trialPanel50()+trialPanel43()+trialPanel42()+trialPanel40()+portfolioPanel()
 for(const s of sports.filter(s=>sportFilter==='all'||sportFilter===s.id)){
  const bets=s.rows(),open=bets.filter(openB).sort((a,b)=>(a.kick||a.at||'').localeCompare(b.kick||b.at||''))
  const closed=bets.filter(paid).sort((a,b)=>settledDay(b).localeCompare(settledDay(a))||(Date.parse(b.settledAt)||0)-(Date.parse(a.settledAt)||0))
  const recent=closed.filter(b=>recentlyClosed(b,now))
  const group=(title,rows)=>'<h3 class="betGroup">'+esc(title)+' <span>'+rows.length+'</span></h3><div class="betGrid">'+rows.map(b=>betCard(b,s)).join('')+'</div>'
  html+='<div class="sportHead"><h2>'+s.icon+' '+s.title+'</h2><button class="link" onclick="go('+s.page+')">Mecze →</button></div>'
  if(!historyMode&&s.short&&robot?.[s.id])html+='<small>Wyniki w bazie · '+robot[s.id].count+'　Prognozy · '+robot[s.id].predicted+'</small>'
  if(historyMode){
   if(!closed.length)html+='<p>Brak rozliczonych kuponów.</p>'
   const byDay=new Map()
   for(const b of closed){
    const key=settledDay(b)
    if(!byDay.has(key))byDay.set(key,[])
    byDay.get(key).push(b)
   }
   for(const [key,rows] of byDay)html+=group(dateLabel(key)||'Data nieznana',rows)
  }else{
   html+=open.length?group('Otwarte',open):'<small>Brak otwartych kuponów.</small>'
   html+=recent.length?group('Rozliczone w ostatnich 24 h',recent):'<small>Brak rozliczeń w ostatnich 24 h.</small>'
  }
 }
 return html
}
function personal(){return sportBoard()}


function insight(e){
 let c=e.ctx,p=e.p
 if(!p||!c?.home)return ''
 let k=p.indexOf(Math.max(...p)),label=pickLabel({home:c.home,away:c.away,side:k})
 let valid=freshOdds(e)
 let form=e.metrics?.form||[]
 let result=scout3(e)+research2(e)+'<div class="reading"><small>Prognoza 1X2 · 90 min + czas doliczony</small><b>'+label+' · '+pc(p[k])+'</b><small>'+(p[k]<(e.threshold??.55)?'Poniżej progu symulacji':'Próg modelu osiągnięty')+'</small></div>'+
 (e.metrics?.venuePoints?'<p>Punkty na mecz · gospodarze u siebie / goście na wyjeździe<br>'+e.metrics.venuePoints.join(' / ')+'</p>':'')+
 (e.threshold===.5?'<small>Próg demo 50% · przewaga w formie domowej lub wyjazdowej, oba składy znane, bez silnego wiatru i intensywnych opadów.</small>':'')+
 (e.metrics?.ensemble?'<div class="reading"><small>FORMA 1.0 · '+(e.metrics.blendActive?'aktywny':'test przedmeczowy')+'</small>'+line('1 / X / 2',e.metrics.ensemble.map(v=>pc(v)).join(' / '))+'</div>':'')+
 (e.explanation?'<details><summary>Dlaczego taki wybór?</summary><p>'+esc(e.reason)+'</p>'+[...e.explanation.support,...e.explanation.risks].map(x=>'<p>• '+esc(x)+'</p>').join('')+'<small>To kontekst decyzji. Brak danych nie przesądza o wyniku.</small></details>':'')+
 (e.shadow094?'<details><summary>Korekta testowa · 1 / X / 2</summary>'+line('Model 0.9.4',e.shadow094.map(v=>pc(v)).join(' / '))+'<small>Bez wpływu na kupon</small></details>':'')+
 (e.metrics?.models?'<details><summary>Porównaj modele · 1 / X / 2</summary>'+Object.entries(comparisonNames).map(([k,n])=>line(n,(k==='p'?(e.metrics.poisson||p):e.metrics.models[k]).map(v=>pc(v)).join(' / '))).join('')+'<small>Kalibracja od 30 wcześniejszych prognoz w sezonie. Liczba próbek: '+Number(e.metrics.models.samples)+'</small></details>':'')+
 '<details><summary>Forma drużyn</summary>'+(form.length?form.map((x,i)=>'<p><b>'+esc(i?c.away:c.home)+'</b><br>'+esc(x.last.join(' · '))+'<br>Gole '+Number(x.gf)+' : '+Number(x.ga)+' w '+Number(x.n)+' meczach</p>').join('')+'<small>Od najnowszego · W wygrana, R remis, P porażka</small>':'<p>Brak historii spotkań.</p>')+'</details>'+
 (!c.lineups?'<p>Składy niepotwierdzone.</p>':'')+(!c.weather?'<small>Brak danych pogodowych.</small>':'')+
 (c.state==='in'?'':valid?line('Betclic · 1 / X / 2',esc(e.prices.Betclic.join(' / '))):'<p>Brak aktualnego kursu Betclic.</p>')
 if(c.state!=='pre'||!c.start||db.paused)return result
 return result+'<details><summary>Moja symulacja · Betclic</summary><form onsubmit="manualBet(event)"><input type="hidden" name="match" value="'+esc(e.name)+'"><input type="hidden" name="league" value="'+esc(e.league)+'"><label>Wynik po 90 minutach<select name="side" onchange="this.form.elements.price.value=this.selectedOptions[0].dataset.od">'+[0,1,2].map(i=>'<option value="'+i+'" data-od="'+(valid?Number(e.prices.Betclic[i]):'')+'" '+(k===i?'selected':'')+'>'+pickLabel({home:c.home,away:c.away,side:i})+'</option>').join('')+'</select></label><div class="duo"><label>Kurs Betclic<input required name="price" inputmode="decimal" value="'+(valid?Number(e.prices.Betclic[k]):'')+'"></label><label>Stawka demo (zł)<input required type="number" step="0.01" min="1" name="amount"></label></div><small>Saldo lokalne '+fmt(balance())+' · tylko na tym urządzeniu</small><button>Zapisz typ demo</button></form></details>'
}

function home(){
 const open=all().filter(openB)
 return sportLinks()+nbaLink()+csLink()+'<div class="pickBoard'+(shelf?' shelf':'')+'" ><div class="between"><h1>Portfel piłki nożnej</h1><button class="link" onclick="go(8)">Kupony →</button></div>'+layoutSwitch()+statusText()+
 '<section class="walletBrief">'+tile('Wolne środki',robot?fmt(cashB()):'—')+tile('W grze',robot?fmt(sumB(open,cost)):'—')+'</section>'+budget2()+dailyBoard()+'</div>'
}
function activity(){
 if(!robot)return 'Brak danych'
 return line(esc(when(robot.updated)),'Sprawdzono mecze · '+(robot.events||[]).length)+all().slice(-3).reverse().map(b=>line(esc(when(b.at)),(b.legs?'AKO':'Kupon')+' · '+fmt(b.stake))).join('')+all().filter(paid).slice(-2).reverse().map(b=>line(esc(b.closed),'Rozliczono · '+gain(net(b)))).join('')
}
function matchRow(e){
 let c=e.ctx||{},m=e.metrics,w=c.weather,live=c.state==='in',p=e.p
 let desc=live?Number(c.minute)+'′ · '+esc(c.score.join(':')):e.result?esc(e.result):esc(c.start||e.kick||'—')
 let code=divisions[e.league]||e.l||'Inne'
 return '<details class="event" data-match="'+esc(JSON.stringify([e.league,e.name,e.fixture,e.at]))+'"><summary><span class="'+(live?'green':'')+'">'+desc+'</span><div><b>'+esc(e.name||e.home+' – '+e.away)+'</b><small>'+esc(code)+(e.fixture?' · '+esc(e.fixture):'')+'</small></div></summary>'+
 (c.reference&&c.state==='pre'?'<p>'+esc(c.reference.book)+' · ESPN · 1 / X / 2<br><b>'+esc(c.reference.odds.join(' / '))+'</b><br><small>Odczyt przedmeczowy · '+esc(when(robot.updated))+' · czas zmiany kursu nieznany</small></p>':'')+
 (p?'<div class="grid odds">'+['Gospodarze','Remis','Goście'].map((s,i)=>tile(s,pc(p[i]))).join('')+'</div>':'<p>Za mało danych do prognozy.</p>')+extraB(m)+
 (p&&Math.max(...p)<(e.threshold??.55)&&!e.result&&!e.at?'<small>Najwyższa ocena '+pc(Math.max(...p))+' · poniżej progu</small>':'')+
 (live?livePanel(e):'')+insight(e)+
 (w?'<p>'+esc(w.city+' · '+w.temp+' °C · wiatr '+w.wind+' km/h')+'</p>':'')+
 (c.lineups?'<details><summary>Składy</summary><p>'+esc(c.lineups.home.join(', '))+'</p><p>'+esc(c.lineups.away.join(', '))+'</p></details>':'')+
 (e.at?'<small>Prognoza z '+esc(when(e.at))+'</small>':'')+
 (e.idx!=null?'<button onclick="openMatch('+e.idx+')">Analiza spotkania</button>':'')+'</details>'
}
function openMatch(i){sel=i;tab=0;go(9)}
function changeFilter(i){filter=i;render()}
function changeKind(i){kind=i;render()}
function list(){
 let events=todayEvents(),fs=robot?.forecasts||[]
 let calendar=matches.map((m,idx)=>({name:m.h+' – '+m.a,idx,league:m.code,l:m.l,p:model(m.x,m.y).p,fixture:m.date})).filter(m=>m.fixture>=day())
 let data=[events,events.filter(e=>e.ctx.state==='in'),calendar.filter(e=>e.fixture===dateNext()),fs.filter(e=>e.actual!=null).reverse(),fs.slice().reverse(),calendar][filter]
 let byLeague=new Map()
 for(let e of data){
  let name=e.name||e.home+' – '+e.away
  if(!name.toLowerCase().includes(q.toLowerCase())||league&&league!==e.league)continue
  let k=divisions[e.league]||e.l||'Pozostałe'
  if(!byLeague.has(k))byLeague.set(k,[])
  byLeague.get(k).push(e)
 }
 $('list').innerHTML=[...byLeague].map(([k,v])=>'<h2>'+esc(k)+'</h2>'+deck(v.sort((a,b)=>(a.ctx?.start||'').localeCompare(b.ctx?.start||'')).map(matchRow).join(''),'fixtures')).join('')||'<p>'+(filter===1?'Brak meczów na żywo.':'Brak meczów dla tych filtrów.')+'</p>'
}
function games(){
 return sportLinks()+nbaLink()+csLink()+'<h1>Mecze piłkarskie</h1>'+layoutSwitch()+'<div class="tabs">'+buttons(['Dzisiaj','Live','Jutro','Zakończone','Prognozy','Terminarz'],filter,'changeFilter')+'</div><div class="duo"><input type="search" aria-label="Szukaj drużyny" placeholder="Szukaj drużyny" value="'+esc(q)+'" oninput="q=this.value;rememberScreen();list()"><select aria-label="Liga" onchange="league=this.value;rememberScreen();list()"><option value="">Wszystkie ligi</option>'+Object.entries(divisions).map(([k,v])=>'<option value="'+k+'" '+(league===k?'selected':'')+'>'+v+'</option>').join('')+'</select></div>'+statusText()+'<div id="list"></div>'
}
function coupons(){
 let shown=all().filter(b=>(!kind||!!b.legs===(kind===1))&&[true,openB(b),paid(b)&&net(b)>0,paid(b)&&net(b)<0][view]).reverse()
 return sportLinks()+nbaLink()+csLink()+'<button onclick="go(7)">← Bot</button><h1>Kupony bota</h1>'+layoutSwitch()+'<div class="tabs">'+buttons(['Wszystkie','Otwarte','Wygrane','Przegrane'],view,'setView')+'</div><div class="tabs">'+buttons(['Każdy typ','AKO','Pojedyncze'],kind,'changeKind')+'</div>'+(deck(shown.map(ticket).join(''))||'<section>Brak kuponów w tej kategorii.</section>')+'<button onclick="go(2)">Portfel ręczny →</button>'
}
function settings(){
 return '<h1>Ustawienia</h1><section>'+alerts2()+'<h2>Wygląd</h2><div class="tabs">'+buttons(['Ciemny','Jasny'],localStorage.theme==='light'?1:0,'theme')+'</div><h2>Instalacja na telefonie</h2><p>iPhone · Safari → Udostępnij → Do ekranu początkowego.</p><p>Android · Chrome → ⋮ → Dodaj do ekranu głównego → Zainstaluj.</p><button onclick="installApp()">Zainstaluj FORMĘ</button></section><section><details><summary>Dane i diagnostyka</summary>'+statusText()+'<p>'+esc([problem,...(robot?.errors||[])].filter(Boolean).map(sourceMessage).join(' · ')||'Brak zgłoszonych błędów')+'</p>'+Object.entries(robot?.reasons||{}).map(([k,v])=>line(esc(k),Number(v))).join('')+'<p>Terminarz i wyniki: ESPN, Football-Data, OpenFootball. Pogoda: Open-Meteo. Kursy: Betclic po podłączeniu źródła. Dane mogą być opóźnione.</p><button onclick="fetchLeague()">Odśwież ligi</button><p>Import sezonu JSON</p><input type=file accept=".json" onchange="this.files[0]?.text().then(JSON.parse).then(loadData).catch(()=>alert(\'Nieprawidłowy plik\'))"></details></section>'
}
function theme(i){localStorage.theme=i?'light':'dark';render()}
function render(){
 rememberScreen()
 if(document.documentElement)document.documentElement.dataset.theme=localStorage.theme||'dark'
 const ids=[1,0,7,11,3,16]
 $('nav').innerHTML=ids.map((n,i)=>'<button '+(n===(page===2||page===10?1:page===8?7:page===9||page>=12&&page!==16?0:page)?'aria-current="page"':'')+' onclick="go('+n+')"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+(n===16?'M3 19h18M4 15l5-6 4 3 7-8m-6 0h6v6':n===11?'M3 4v5h5M3 9a9 9 0 1 1 0 6M12 7v5l3 2':icons[n===3?3:i])+'"/></svg>'+['Start','Mecze','Bot','Historia','Statystyki','Rozwój AI'][i]+'</button>').join('')
 const expanded=[...openPanels(),...restoreOpen]
 $('app').innerHTML=page===16?aiPanel():page>=13?sportScreen(addedSports.find(s=>s.page===page)):page===12?csPanel():page===11?sportBoard(true):page===10?nbaPanel():page===1?personal():page===7?home():page===0?games():page===8?coupons():page===3?'<h1>Statystyki</h1><section>'+reportsB()+'</section>':page===2?'<button onclick="go(1)">← Start</button><h1>Moje typy</h1><section>'+line('Na tym urządzeniu',fmt(balance()))+'<button onclick="db.paused=!db.paused;save()">'+(db.paused?'Wznów':'Wstrzymaj')+'</button> <button onclick="download()">Eksport</button>'+rows()+'</section>':page===9?'<button onclick="go(0)">← Mecze</button><div id="liveDetail"></div><section id="detail"></section>':settings()
 if(page!==3)chartSelection=null
 if(page===3&&chartSelection){
  const graph=document.querySelector?.('.balanceChart')
  const point=settlementOrder().findIndex(b=>winKey(b)===chartSelection)+1
  if(graph&&point)chartRead(graph,{point})
 }
 if(page===0)list()
 if(page===9){
  if(restoringMatch)$('detail').textContent='Odtwarzanie analizy meczu…'
  else {detail();refreshDetail()}
 }
 if(expanded.length)for(const d of document.querySelectorAll('main details')){
  const id=panelId(d)
  if(expanded.includes(id)){d.open=true;restoreOpen=restoreOpen.filter(x=>x!==id)}
 }
}

function research2(e){
 const p=e.profile
 if(!p)return ''
 const form=f=>f.n+' mecz. · '+f.points+' pkt · '+f.gf+'–'+f.ga
 return '<details class="scout"><summary>Forma i obciążenie drużyn</summary>'+p.teams.map((t,i)=>'<h3>'+esc(i?e.ctx.away:e.ctx.home)+'</h3>'+(t?
 [...new Map(t.form.map(f=>[f.n,f])).values()].map(f=>line('Ostatnie '+f.n,form(f))).join('')+
 (t.venue?line(i?'Wyjazdy':'U siebie',form(t.venue)):'')+
 line('Dni od meczu / mecze w 14 dni',t.gap+' / '+t.load)+line('Rywal · średnia pkt/mecz',t.opposition)+line('Czyste konta',t.clean+' / '+t.form[1].n):'Brak historii')).join('')+
 line('Bezpośrednie · 1 / X / 2',p.h2h.join(' / '))+'<small>Historia ligowa · do 5 bezpośrednich spotkań. Dane porównawcze.</small></details>'
}
function budget2(){
 if(robot?.round)return ''
 if(robot?.lab)return '<p>Portfel główny · tylko rozliczenia. Nowe próby znajdziesz w statystykach.</p>'
 const a=robot?.dashboard?.account
 return a?'<details class="scout"><summary>Na nowe kupony · '+fmt(a.available)+'</summary>'+line('Kapitał demo',fmt(a.equity))+line('Rezerwa 25%',fmt(a.reserve))+'<small>Wolne środki obejmują rezerwę. Minimalna stawka to 100 zł demo.</small></details>':''
}
function daily2(){
 const d=robot?.dashboard
 if(!d)return ''
 const days=Object.entries(d.days),groups=Object.entries(d.groups)
 const bar=(name,v,max,sub)=>'<div class="meter2">'+line(esc(name),fmt(v))+'<div><i style="width:'+100*Math.abs(v)/max+'%;background:var(--'+(v<0?'bad':'accent')+')"></i></div><small>'+esc(sub)+'</small></div>'
 const scale=Math.max(1,...days.map(([,r])=>Math.abs(r.net)))
 const limit=Math.max(1,...groups.map(([,r])=>Math.abs(r.net)))
 return budget2()+(d.issues.length?'<p class="amber">'+esc(d.issues.join(' · '))+'</p>':'')+
 '<details class="scout"><summary>Raporty dzienne · '+days.length+'</summary><small>Wynik według dnia rozliczenia. Bieżący dzień jest w toku.</small>'+
 days.map(([date,r])=>bar(date,r.net,scale,'Nowe '+r.placed+' · wygrane '+r.won+' · przegrane '+r.lost+' · zwroty '+r.refund)+line('Stawki rozliczone / wypłaty',fmt(r.turnover)+' / '+fmt(r.returned))+line('Kapitał',fmt(r.equity))+line('Trafione prognozy',r.hits+' / '+r.forecasts)).join('')+'</details>'+
 '<details class="scout"><summary>Wynik według rodzaju kuponu</summary>'+line('Maks. spadek na koniec dnia',pc(d.drawdown))+'<small>Grupy się pokrywają. Długość paska pokazuje wielkość zysku lub straty.</small>'+
 groups.map(([k,g])=>bar(k,g.net,limit,'Wygrane '+g.won+' / '+g.n+' · ROI '+(100*g.net/g.staked).toFixed(1)+'%')).join('')+'</details>'
}
function alerts2(){
 return '<h2>Rozliczenia demo</h2><small>Po odświeżeniu w otwartej aplikacji lub po powrocie. Bez powiadomień w tle po zamknięciu.</small><button onclick="enable2(this)">'+(localStorage.alerts2?'Wyłącz':'Włącz')+' powiadomienia</button>'
}
async function enable2(btn){
 if(localStorage.alerts2){localStorage.removeItem('alerts2');render();return}
 if(!robot){btn.textContent='Poczekaj na dane';return}
 try{
 if(!window.Notification||!navigator.serviceWorker)throw Error()
 if(await Notification.requestPermission()!=='granted'){btn.textContent='Brak zgody w ustawieniach telefonu';return}
 localStorage.alerts2=JSON.stringify(all().filter(paid).map(winKey))
 render()
 }catch{btn.textContent='Powiadomienia niedostępne w tej przeglądarce'}
}
async function notify2(){
 if(!localStorage.alerts2||!robot||Notification.permission!=='granted')return
 const seen=new Set(JSON.parse(localStorage.alerts2)),fresh=all().filter(b=>paid(b)&&!seen.has(winKey(b)))
 if(!fresh.length)return
 const reg=await navigator.serviceWorker.ready
 if(!localStorage.alerts2)return
 await reg.showNotification('FORMA · rozliczono '+fresh.length+' kuponów demo',{body:'Wynik łącznie '+fmt(sumB(fresh,net)),tag:'forma-results'})
 fresh.forEach(b=>seen.add(winKey(b)))
 localStorage.alerts2=JSON.stringify([...seen])
}

function scout3(e){
 const x=e.lab
 if(!x)return ''
 return '<details class="scout"><summary>Analiza 3.5 · '+esc(x.reason)+'</summary>'+(e.coverage?line('Braki danych',esc(e.coverage.missing.join(', ')||'Brak')):'')+
 line('Prognoza badawcza 1 / X / 2',x.p.map(pc).join(' / '))+
 (x.book&&x.edge==null?'<small>LIVE · kurs obliczony z prognozy. Brak wyceny bukmachera.</small>':x.book?line(esc(x.book)+' · przewaga modelu',(100*x.edge).toFixed(1)+'%'):'<small>Brak kursu zewnętrznego</small>')+
 x.players.map(t=>'<h3>'+esc(t.team)+'</h3>'+line('Ustawienie',esc(t.shape||'—'))+
 line('Zmiany w jedenastce',t.changed??'—')+line('Poprzednie składy',t.sample)+
 (t.missing.length?'<p>Poza jedenastką · '+esc(t.missing.join(', '))+'</p>':'')+
 '<small>'+esc(t.reports.join(', ')||'Brak raportu medycznego')+'</small>').join('')+
 Object.values(x.windows).map(w=>'<h3>Ostatnie '+w.span+' min</h3>'+Object.entries(w.delta).map(([k,v])=>line(({shots:'Strzały',target:'Celne',corners:'Rożne',xg:'xG'})[k],v.join(' / '))).join('')).join('')+
 '<h3>Porównanie 1 / X / 2</h3>'+Object.entries(x.models).map(([k,p])=>line(esc(k),p.map(pc).join(' / '))).join('')+'</details>'
}
function lab3(full){
 const x=robot?.lab
 if(!x)return ''
 const a=x.account,labels=['1','X','2']
 const summary='<section class="scout"><small class="eyebrow">PIŁKA NOŻNA · DEMO</small>'+line('Status',robot.paused?'Pauza':'Tryb ciągły')+line('Kapitał',fmt(a.value))+line('W grze',fmt(a.held))+
 line('Kupony na dziś',robot.todayCount??0)+
 '<small>W teście 3.9 stawka 500 zł jest tylko symulacją porównawczą.</small>'
 if(!full)return summary+(all().some(b=>b.book==='FORMA LIVE · kurs modelowy')?'<small>Saldo obejmuje symulacje LIVE po kursach modelowych. To nie są kursy bukmachera.</small>':'')+'<button class="link" onclick="go(3)">Wyniki i analiza strat →</button></section>'
 const losses=(list,title)=>'<details class="scout"><summary>'+title+'</summary>'+ (list.map(r=>'<h3>'+esc(when(r.at))+' · −'+fmt(r.cost)+'</h3>'+r.legs.map(l=>'<b>'+esc(l.match)+'</b>'+line('Typ / wynik',labels[l.side]+' / '+esc(l.result))+
 line('Szansa modelu',pc(l.probability))+'<p>'+esc(l.risks.join(' · ')||'Brak zapisanych ostrzeżeń')+'</p>'+
 (l.alternatives.length?'<small>Trafne modele porównawcze · '+esc(l.alternatives.join(', '))+'</small>':'')).join('')).join('')||'Brak strat')+'</details>'
 return summary+'<details><summary>Kalibracja bieżącej wersji</summary><small>Prognoza / trafność / wynik</small>'+((x.calibration||[]).map(g=>line((g.phase==='in'?'LIVE':'Przed meczem')+' · '+esc(g.book)+' · '+esc(g.band)+' ('+g.n+')',pc(g.prob)+' / '+pc(g.hit)+' / '+fmt(g.net))).join('')||'<p>Czekamy na rozliczenia nowych kuponów.</p>')+'</details>'+(x.segments||[]).map(g=>line(esc(g.label)+' · rozliczone '+g.closed+' / '+g.n,fmt(g.net))).join('')+line('Rozliczone prognozy',x.finished+' / '+x.samples)+line('Próby',x.trials)+
 '<small>Kursy ESPN są referencyjne. Pierwsza prognoza każdej fazy liczy się do oceny modeli.</small>'+
 x.tickets.map(t=>'<div class="reading"><b>'+esc(t.name)+'</b><small>'+esc(when(t.at))+' · '+esc(t.book)+' · '+(t.phase==='in'?'LIVE':'przed meczem')+'</small>'+line('Typ '+labels[t.side]+' · kurs '+t.od,fmt(t.stake))+line('Wynik',t.ret==null?'W grze':fmt(t.ret-t.stake))+'</div>').join('')+'</section>'+
 losses(x.failed,'Ostatnie straty')+
 '<details class="scout"><summary>Ocena modeli i decyzje</summary><small>Niższy błąd Briera jest lepszy. Waga 0 oznacza obserwację.</small>'+
 Object.entries(x.stats).map(([phase,models])=>'<h3>'+(phase==='in'?'LIVE':'Przed meczem')+'</h3>'+Object.entries(models).map(([k,m])=>line(esc(k)+' · '+m.n,m.brier+' · waga '+m.weight)).join('')).join('')+
 '<h3>Dzisiejsze zapisy</h3>'+Object.entries(x.reasons).map(([k,v])=>line(esc(k),v)).join('')+'</details>'
}

function comparison34(){
 const x=robot?.comparison
 if(!x)return ''
 return '<h2>Porównanie strategii</h2><small>Od '+esc(when(x.started))+' · A to portfel główny. B–F mają osobne salda po 10 000 zł demo. Te same mecze mogą się powtarzać między strategiami.</small>'+
 Object.entries(x.bots).map(([k,b])=>'<details class="scout"><summary>'+k+' · '+esc(b.name)+' · '+fmt(b.value)+'</summary>'+
 line('Wygrane / rozliczone',b.won+' / '+b.n)+line('Otwarte · '+b.open,fmt(b.held))+line('Wynik',fmt(b.value-(robot?.initial||100000)))+
 line('ROI',b.staked?((b.value-(robot?.initial||100000))*100/b.staked).toFixed(1)+'%':'—')+line('Maks. spadek',pc(b.drawdown))+line('Błąd Briera',b.brier==null?'—':b.brier.toFixed(3))+
 b.openBets.map(t=>'<div class="reading"><b>'+esc(t.name)+'</b>'+line('Typ '+['1','X','2'][t.side]+' · '+t.od,fmt(t.stake))+'<small>'+esc(t.book)+'</small></div>').join('')+
 b.errors.map(t=>'<div class="reading"><b>'+esc(t.name)+' · '+esc(t.result)+'</b>'+line('Typ '+['1','X','2'][t.side]+' · '+pc(t.confidence),'−'+fmt(t.cost))+'<small>'+esc(when(t.at))+' · '+esc(t.book)+'</small><p>Braki w zapisie · '+esc(t.missing.join(', ')||'—')+'</p><small>Trafne modele · '+esc(t.alternatives.join(', ')||'—')+'</small></div>').join('')+'</details>').join('')+
 '<details class="scout"><summary>Jakość danych · '+(x.quality.total||0)+' meczów</summary><small>W ilu meczach zabrakło poszczególnych danych w ostatnim odczycie</small>'+
 Object.entries(x.quality).filter(([k])=>k!=='total').map(([k,v])=>line(esc(k),v)).join('')+'</details>'+
 '<details class="scout"><summary>Historyczna trafność prognoz</summary><small>Prognozy przedmeczowe według deklarowanej szansy. Niższy błąd Briera jest lepszy. Bez symulowania wypłat.</small>'+
 (x.history.map(r=>'<h3>'+esc(r.model)+' · '+esc(r.band)+'</h3>'+line('Próba',r.n)+line('Prognoza / trafność',pc(r.confidence)+' / '+pc(r.hit))+line('Błąd Briera',r.brier)).join('')||'Brak archiwum')+'</details>'
}

function nbaLink(){
 const n=robot?.nba
 return '<button class="scout" onclick="go(10)">NBA · '+(n?n.events.length+' meczów · otwarte kupony '+n.bets.filter(openB).length:'Mecze i portfel demo')+' →</button>'
}
function nbaPanel(){
 const n=robot?.nba
 let html='<button onclick="go(1)">← Start</button><h1>NBA · demo</h1>'
 if(!n)return html+'<p>Oczekiwanie na pierwszy skan NBA.</p>'
 const open=n.bets.filter(openB),closed=n.bets.filter(paid)
 const status={Out:'Nie zagra',Questionable:'Występ niepewny',Doubtful:'Występ mało prawdopodobny',Probable:'Prawdopodobnie zagra','Day-To-Day':'Decyzja przed meczem',Available:'Dostępny',Suspended:'Zawieszony'}
 const stale=Date.now()-Date.parse(n.updated)>900000
 html+='<section>'+line('Ostatni skan',esc(when(n.updated)))+(stale?'<p>Dane sprzed ponad 15 minut.</p>':'')+(n.paused?'<p>Skanowanie trwa · kupony wstrzymane</p>':'')+
 (n.errors||[]).map(e=>'<small>'+esc(sourceMessage(e))+'</small>').join('')+
 '<div class="duo">'+tile('Wolne środki',fmt(n.account.free))+tile('W grze',fmt(n.account.held))+'</div>'+
 line('Wynik po rozliczeniach',gain(n.account.value-1000000))+
 '<small>Osobny portfel · start 10 000 zł. Zwycięzca z dogrywką. Model testowy · próg 40% przed meczem i 55% LIVE. Kupon kontrolny oznacza ujemną przewagę według modelu.</small></section>'
 const slip=b=>'<section><small>'+esc(when(b.kick))+' · '+(b.phase==='in'?'LIVE':'Przed meczem')+'</small><h3>'+esc(b.teams.join(' – '))+'</h3>'+
 line(esc(b.teams[b.side]),pc(b.p[b.side]))+line('Stawka demo',fmt(b.stake))+line(esc(b.book),Number(b.od).toFixed(2).replace('.',','))+
 (b.control?'<small>Kupon kontrolny</small>':'')+
 (openB(b)?line('Możliwy zwrot',fmt(possible(b))):line(b.void?'Zwrot stawki':esc(b.result.join(' : ')),gain(net(b))))+'<small>Zapis '+esc(when(b.at))+'</small></section>'
 html+='<h2>Mecze · najbliższe 24 h i LIVE</h2>'
 html+=n.events.map(m=>'<details class="scout" data-match="nba-'+esc(m.id)+'"><summary>'+esc(when(m.kick))+' · '+esc(m.teams.join(' – '))+(m.state==='in'?' · '+esc(m.score.join(':'))+' · '+esc(m.period)+' / '+esc(m.clock):'')+'</summary>'+
 line('Decyzja',esc(m.reason))+(m.changed?line('Zmiana raportu kadrowego',esc(when(m.changed))):'')+(m.odds?line(esc(m.book),m.odds.map(x=>Number(x).toFixed(2)).join(' / ')):'')+
 m.teams.map((t,i)=>'<h3>'+esc(t)+'</h3>'+(m.p?line('Prognoza zwycięstwa',pc(m.p[i]))+line('Wygrane / ostatnie mecze',m.wins[i]+' / '+m.n[i])+line('Średnia różnica pkt (limit ±25)',m.margin[i])+line('Odstęp między meczami',m.rest[i]+' h'):'')+
 '<p>Pierwsza piątka · '+esc(m.starters[i]?.join(', ')||'brak potwierdzenia')+'</p><small>Raport kadrowy · '+(m.absent[i]?.map(([who,s])=>esc(who)+' — '+(status[s]||'status do weryfikacji')).join(', ')||'brak wpisów, dostępność niepotwierdzona')+'</small>').join('')+'</details>').join('')||'<p>Brak spotkań w aktualnym odczycie.</p>'
 return html+'<h2>Otwarte kupony · '+open.length+'</h2>'+open.map(slip).join('')+'<details><summary>Rozliczone · '+closed.length+'</summary>'+closed.reverse().map(slip).join('')+'</details>'
}

restoreScreen()

function csSource(e){
 return '<small><a target="_blank" rel="noopener" href="https://cs2odds.com/matches/'+encodeURIComponent(e.slug)+'">CS2Odds ↗</a>'+(e.book?' · '+esc(e.book)+' · zwycięzca serii · '+esc(when(e.quoted)):'')+'</small>'
}
function csLink(){
 const c=robot?.cs2
 return '<button class="scout" onclick="go(12)">🎮 CS2 · '+(c?'serie '+c.events.length+' · otwarte kupony '+c.bets.filter(openB).length:'Mecze i wyniki')+' →</button>'
}
function csStats(){
 const c=robot?.cs2
 if(!c)return ''
 const group=(title,bets)=>{
  const done=bets.filter(b=>paid(b)&&!b.void),turnover=sumB(done,cost),profit=sumB(done,net)
  return '<h3>'+title+'</h3>'+line('Wygrane / rozliczone',done.filter(b=>net(b)>0).length+' / '+done.length)+line('Wynik netto',gain(profit))+line('Zwrot ze stawek',turnover?pc(profit/turnover):'—')
 }
 return '<details class="scout"><summary>🎮 Counter-Strike 2 · wyniki testu</summary>'+group('Dodatnia przewaga przy zapisie',c.bets.filter(b=>!b.control))+group('Kontrolne',c.bets.filter(b=>b.control))+'</details>'
}
function csPanel(){
 const c=robot?.cs2
 const title='<button onclick="go(1)">← Start</button><h1>🎮 Counter-Strike 2</h1>'
 if(!c)return title+'<p>Brak aktualnego odczytu CS2.</p>'
 const open=c.bets.filter(openB)
 return title+'<section>'+line('Ostatni skan',esc(when(c.updated)))+line('Serie w bazie wyników',Object.keys(c.history||{}).length)+(Date.now()-Date.parse(c.updated)>900000?'<p>Dane sprzed ponad 15 minut.</p>':'')+(c.errors||[]).map(x=>'<p>'+esc(sourceMessage(x))+'</p>').join('')+
 line('Otwarte kupony',open.length)+line('W grze',fmt(sumB(open,cost)))+line('Wynik od startu',gain(sumB(c.bets.filter(paid),net)))+
 '<small>Demo · 100 zł za serię. Prognoza z kursów po odjęciu marży, bez wybranej oferty. Forma uwzględniana od 8 serii na drużynę. Brak danych o zmianach składu i kursów LIVE. Kupony kontrolne mają zerową lub ujemną szacowaną przewagę.</small></section>'+csStats()+
 '<h2>Serie w najbliższych 24 h i LIVE</h2>'+
 (c.events.map(e=>'<details class="scout" data-match="cs-'+esc(e.id)+'"><summary>'+esc(when(e.kick))+' · '+esc(e.teams.join(' – '))+' · '+esc(e.reason)+'</summary>'+
 '<small>'+esc(e.event||'CS2')+(e.bo?' · BO'+esc(e.bo):'')+'</small>'+
 (e.p?line('Prognoza · '+esc(e.teams[e.side]),pc(e.p[e.side]))+line('Kurs na zwycięstwo',Number(e.od).toLocaleString('pl-PL'))+line('Szacowana przewaga',pc(e.edge))+line('Model',e.form?'Kursy i forma':'Tylko kursy'):'')+
 (e.tracking?line('Kurs przy zapisie → teraz · '+esc(e.tracking.team),esc(e.tracking.first+' → '+e.tracking.last))+line('Min. / maks. · '+esc(e.tracking.book),esc(e.tracking.low+' / '+e.tracking.high))+'<small>Odczyt '+esc(when(e.tracking.at))+'</small>':'')+
 (e.n?line('Źródła kursów',e.books)+e.teams.map((t,i)=>line('Wygrane · '+esc(t),e.wins[i]+' / '+e.n[i])).join(''):'')+csSource(e)+'</details>').join('')||'<p>Brak serii w aktualnym odczycie.</p>')+
 '<h2>Otwarte kupony</h2><div class="betGrid">'+open.map(b=>betCard(b,sports.find(s=>s.id==='cs2'))).join('')+'</div><button onclick="selectSport(\'cs2\');go(11)">Historia CS2 →</button>'
}

function sourceMessage(value){
 const t=String(value||'')
 return /HTTPError|TypeError|URLError|TimeoutError|Traceback|SyntaxError|Failed to fetch/i.test(t)?'Nie udało się pobrać danych ze źródła. Sprawdź godzinę ostatniego skanu.':t
}
function trialView(){
 const t=robot?.trial39
 if(!t)return ''
 const names={why:'Powody wysokości stawek',paired:'Modele na kuponach piłkarskich · po 100 zł poza saldem',sports:'Dyscypliny',wallet:'Oddzielne portfele',source:'Źródła kursów',stake:'Stawki demo',confidence:'Kalibracja',phase:'Przed meczem i LIVE',nba:'NBA · grupy mogą się pokrywać',shadow:'Symulacja stawek strategii głównej · poza saldem',comparison:'Portfele piłkarskie B–F · poza saldem'}
 const wallet={B:'Statystyka',C:'LIVE',D:'Przed meczem',E:'Różnica kursowa',F:'Połączone modele'}
 const show=(label,x)=>'<div class="aiRow">'+line(esc(label),x.n?gain(x.net):'—')+
 '<small>'+x.wins+'/'+x.n+' trafionych · oczekuje '+x.open+' · zwroty '+x.void+
 (x.n?'<br>ROI '+x.roi+'% · trafność '+pc(x.wins/x.n)+'<br>Prognoza '+pc(x.prob)+' · Brier '+x.brier:'')+'</small></div>'
 const parts=Object.entries(t.groups).map(([k,g])=>'<details><summary>'+esc(names[k]||k)+'</summary>'+Object.entries(g).map(([label,x])=>show(k==='sports'?aiSport(label):k==='comparison'?wallet[label]||label:label,x)).join('')+'</details>').join('')
 const ended=Date.parse(robot.updated)>=Date.parse(t.end)
 return '<section><h2>FORMA 3.9 · test 72 h</h2><p>'+when(t.start)+' – '+when(t.end)+' · '+(ended?'Koniec przyjmowania prób':'Trwa zbieranie prób')+'</p>'+
 show('Wszystkie próby demo',t.total)+line('Różne mecze · cel 20–50 na dobę',t.days.join(' / '))+
 line('Betclic',esc(robot.betclicStatus||'Brak informacji'))+parts+
 '<details><summary>Historia wag piłki nożnej</summary>'+t.weights.slice().reverse().map(w=>'<p>'+when(w.at)+' · '+esc(w.reason)+'</p>'+Object.entries(w.value).map(([phase,m])=>'<small>'+(phase==='in'?'LIVE':'Przed meczem')+' · '+esc(Object.entries(m).map(([k,v])=>k+' '+v).join(' · '))+'</small><br>').join('')).join('')+'</details>'+
 '<details><summary>Decyzje ze skanów · z powtórzeniami</summary>'+Object.entries(t.reasons).map(([s,g])=>'<h3>'+esc(aiSport(s))+'</h3>'+Object.entries(g).map(([k,v])=>line(esc(sourceMessage(k)),v)).join('')).join('')+'</details></section>'
}

function trialPanel40(){
 const t=robot?.trial40
 if(!t)return ''
 const metric=(name,x)=>'<div class="aiRow">'+line(esc(name),x.n?gain(x.net):'—')+
 '<small>'+x.count+' kuponów · '+x.open+' otw. · '+x.void+' zwrotów'+
 (x.n?'<br>'+x.wins+'/'+x.n+' trafionych · ROI '+x.roi+'% · Brier '+x.brier:'')+'</small></div>'
 const list=(obj,fn)=>Object.entries(obj).map(([k,x])=>fn(k,x)).join('')
 const stale=Date.now()-Date.parse(t.updated)>900000
 return '<section><h2>FORMA 4.0 · test demo</h2><small>'+esc(when(t.start))+' – '+esc(when(t.end))+
 ' · 100 zł za kupon</small>'+metric('Portfel główny',t.pools['Główna'])+
 '<p class="'+(stale?'red':'')+'">'+(stale?'Dane sprzed ponad 15 minut · ':'')+'Skan '+esc(when(t.updated))+'</p>'+
 '<small>Betclic · '+esc(robot.betclicStatus||'Brak odczytu')+' · '+t.betclic.count+' kuponów</small>'+
 (t.late.length?'<details><summary>Bez wyniku ponad 6 h od startu · '+t.late.length+'</summary>'+t.late.map(n=>'<p>'+esc(n)+'</p>').join('')+'</details>':'')+
 '<details><summary>Portfele i dostępne środki</summary><small>Salda obejmują całą historię. Wyniki poniżej dotyczą testu 4.0.</small>'+
 list(t.accounts,(k,x)=>metric(k,t.pools[k])+line('Wolne',fmt(x.free))+line('W grze',fmt(x.held)))+'</details>'+
 '<details><summary>Kursy rynkowe · '+t.market.n+' z 300 rozliczeń</summary><small>W tym próby kontrolne i diagnostyczne. Próg 60% służy do porównania.</small>'+
 metric('Wszystkie rynkowe',t.market)+metric('Od 60%',t.high)+metric('Poniżej 60%',t.low)+metric('Tylko Betclic',t.betclic)+'</details>'+
 '<details><summary>Mecze i dyscypliny</summary><p>Cel 20–50 na dobę · '+t.days.join(' / ')+'</p>'+
 list(t.sports,(k,x)=>metric(aiSport(k),x))+'<small>Najdłuższa przerwa między skanami · '+t.maxGap+' min</small></details>'+
 '<details><summary>Wagi modeli piłkarskich</summary><small>Wagi względne. Ostatnie zmiany wag lub powodów decyzji.</small>'+
 t.audit.slice(-5).reverse().map(a=>'<h3>'+esc(when(a.at))+'</h3>'+list(a.models,(p,m)=>'<p>'+(p==='in'?'LIVE':'Przed meczem')+'</p>'+list(m,(k,v)=>line(esc(k),v[0])+'<small>'+esc(v[1]||'Brak uzasadnienia')+'</small>'))).join('')+'</details></section>'
}

var level42=0
function switch42(n){
 level42=n
 const panel=document.getElementById('trial42')
 if(panel){
  panel.outerHTML=trialPanel42()
  document.querySelector('#trial42 [aria-pressed=true]')?.focus({preventScroll:true})
 }
}
function clock42(end,now=Date.now()){
 const left=Math.ceil((Date.parse(end)-now)/1000)
 if(!Number.isFinite(left))return 'Oczekiwanie na dane'
 if(left<=0)return 'Test zakończony'
 const pad=n=>String(n).padStart(2,'0')
 return 'Pozostało '+[Math.floor(left/3600),Math.floor(left/60)%60,left%60].map(pad).join(':')
}
function timestamp42(s){
 return new Date(s).toLocaleString('pl-PL',{timeZone:'Europe/Warsaw',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit'})
}
function tick42(){
 const timer=document.getElementById("clock50");if(timer&&robot?.trial50)timer.textContent=clock42(robot.trial50.end)
 const target=document.getElementById('clock42')
 if(target&&robot?.trial42)target.textContent=clock42(robot.trial42.end)
}
setInterval(()=>{if(!document.hidden)tick42()},1000)
document.addEventListener('visibilitychange',tick42)
function trialPanel42(){
 const t=robot?.trial42
 if(!t)return ''
 const k=level42||0,a=t.accounts[k],n=a.wins+a.losses
 const pct=p=>(p*100).toLocaleString('pl',{maximumFractionDigits:2})+'%'
 const score=p=>p==null?'—':p.toFixed(4).replace('.',',')
 const finished=Date.now()>=Date.parse(t.end)
 const tabs=[0,70,80,90].map(i=>'<button aria-pressed="'+(k===i)+'" onclick="switch42('+i+')">'+(i?'≥ '+i+'%':'Baza')+'<small>'+gain(t.accounts[i].net)+'</small></button>').join('')
 const rows=t.rows.filter(x=>x.levels.includes(k)).reverse()
 const cards=rows.map(x=>'<div class="t42row">'+line(esc(x.name),x.ret==null?'Otwarty':x.void?'Zwrot':gain(x.ret-10000))+
 '<small>'+esc(when(x.at))+' · '+esc(x.book)+'</small><br>Typ <b>'+esc(x.pick)+'</b> · kurs '+esc(x.od)+' · '+pct(k?x.prob:x.base)+
 '<br><small>Baza '+pct(x.base)+' · Progi '+pct(x.prob)+(x.rollback?' · przywrócono bazę':'')+
 (x.notes.length?' · '+esc(x.notes.join(' · ')):'')+'</small></div>').join('')
 return '<section id="trial42"><div class="between"><h2>FORMA 4.2 · 72 h</h2><b class="eyebrow" id="clock42" role="timer">'+clock42(t.end)+'</b></div>'+
 '<small>'+esc(timestamp42(t.start))+' – '+esc(timestamp42(t.end))+' · czas polski<br>Start 10 000 zł na wariant · 100 zł za kupon</small>'+
 '<div class="t42grid"><div class="t42tabs" role="group" aria-label="Wariant testu">'+tabs+'</div><div aria-live="polite">'+
 '<div class="fundNumbers">'+[['Saldo',fmt(a.balance)],['Wolne',fmt(a.free)],['W grze',fmt(a.held)]].map(([l,v])=>'<div><small>'+l+'</small><strong>'+v+'</strong></div>').join('')+'</div>'+
 line('Wynik',gain(a.net))+line('Trafność · '+a.wins+' z '+n,n?pct(a.wins/n):'—')+
 line('ROI rozliczonych',a.roi==null?'—':a.roi+'%')+line('Otwarte / zwroty',a.open+' / '+a.void)+
 '<details><summary>Kupony · '+a.count+'</summary>'+(cards||'<p>Brak kuponów spełniających warunki.</p>')+'</details></div></div>'+
 '<small>'+(k?'Próg dotyczy prognozy w chwili wyboru. Kupon może trafić do kilku wariantów.':'Baza · zasady 4.0 bez progów 70/80/90%. Piłka nożna od 40% przed meczem i od 55% LIVE. Pozostałe warunki kwalifikacji pozostają w mocy.')+' Kursy modelowe i zewnętrzne są oznaczone przy kuponach.</small>'+
 (t.issues?.length?'<p class="red">Niepełny skan · '+esc(t.issues.join(', '))+'</p>':'')+
 (t.independentSince?'<details><summary>Jak baza wybiera mecze?</summary><p>Osobna historia decyzji od pierwszego skanu. Oceniane są aktualne kursy. Poniżej decyzje z ostatniego skanu.</p>'+
 Object.entries(t.reasons||{}).map(([id,counts])=>'<b>'+esc(({football:'Piłka nożna',nba:'NBA',cs2:'CS2',nhl:'NHL',tennis:'Tenis',dota:'Dota 2'})[id]||id)+'</b>'+Object.entries(counts).map(([r,n])=>line(esc(r),n)).join('')).join('')+'</details>':'')+
 '<details><summary>Porównanie prognoz i jakość danych</summary><p>Błąd Briera · im niższy, tym lepiej. Ta sama próba dla obu prognoz.</p>'+
 line('Historia · '+t.history.n+' ocen',score(t.history.base)+' → '+score(t.history.candidate))+
 line('Test · '+t.audit.n+' ocen',score(t.audit.base)+' → '+score(t.audit.candidate))+
 '<small>Po co najmniej 20 rozliczonych zmianach oceny wracamy do bazy, gdy błąd korekty przewyższa bazowy o ponad 0,002. Otwarte stawki zmniejszają wolne środki. Saldo uwzględnia wyłącznie rozliczenia przed końcem testu.</small>'+
 line('Pierwszy skan',esc(timestamp42(t.first)))+line('Liczba skanów',t.scans)+line('Najdłuższa przerwa',t.maxGap+' min')+line('Pominięte wpisy',t.excluded)+line('Bez środków we wszystkich wariantach',t.noFunds||0)+'</details>'+
 '<small class="'+(!finished&&Date.now()-Date.parse(t.updated)>900000?'red':'')+'">Ostatni skan '+esc(timestamp42(t.lastScan||t.updated))+(finished&&!t.closed?' · oczekiwanie na końcowy zapis':!finished&&Date.now()-Date.parse(t.updated)>900000?' · dane sprzed ponad 15 minut':'')+'</small></section>'
}

function trialPanel43(){
 const t=robot?.trial43
 if(!t)return ''
 const pct=n=>Number(n).toLocaleString('pl',{maximumFractionDigits:2})+'%'
 const labels={base:'Baza zewnętrzna',value:'Przewaga ≥ 3%',70:'≥ 70%',80:'≥ 80%',90:'≥ 90%',betclic:'Betclic · osobno',model:'Modelowe · osobno'}
 const sample=t.accounts['80']
 const groups=['base','value','70','80','90','betclic','model'].map(k=>{
  const a=t.accounts[k],n=a.wins+a.losses
  const rows=t.rows.filter(x=>x.levels.includes(k)).reverse()
  return '<details><summary>'+esc(labels[k])+' · '+gain(a.net)+' · ROI '+(n?pct(a.roi):'—')+'</summary>'+
   line('Saldo',fmt(a.balance))+line('Wolne / zamrożone',fmt(a.free)+' / '+fmt(a.held))+
   line('Trafione / przegrane',a.wins+' / '+a.losses)+line('Otwarte / zwroty',a.open+' / '+a.void)+
   line('Błąd Briera',a.brier==null?'—':a.brier.toFixed(4).replace('.',','))+
   (rows.map(x=>'<div class="t42row">'+line(esc(x.name),x.ret==null?'Otwarty':x.void?'Zwrot':gain(x.ret-10000))+
    'Typ <b>'+esc(x.pick)+'</b> · '+pct(x.prob*100)+' · kurs '+esc(x.od)+
    '<br><small>'+esc(x.book)+' · '+esc(timestamp42(x.at))+(k==='model'?'':' · oczekiwana przewaga '+pct(x.edge*100))+'</small></div>').join('')||'<p>Brak zakwalifikowanych kuponów.</p>')+'</details>'
 }).join('')
 return '<section id="trial43"><h2>FORMA 4.3 · test rentowności</h2>'+
 '<small>Demo · 10 000 zł na wariant · 100 zł za kupon. Wyniki przed kosztami. Progi i Betclic wymagają przewagi co najmniej 3% (prognoza × kurs − 1). Warianty mogą zawierać te same mecze.</small>'+
 line('Próg 80% · rozliczone', (sample.wins+sample.losses)+' / 100')+
 '<small>Betclic · '+esc(robot.betclicStatus||'brak potwierdzenia')+'</small>'+
 groups+'<small>Start '+esc(timestamp42(t.start))+' · skany '+t.scans+' · najdłuższa przerwa '+t.maxGap+' min<br>Ostatni skan '+esc(timestamp42(t.lastScan))+'</small>'+
 (t.issues.length?'<p class="red">Niepełny skan · '+esc(t.issues.join(', '))+'</p>':'')+'</section>'
}

async function notify50(){
 const t=robot?.trial50
 if(!t||!localStorage.alerts2||!window.Notification||Notification.permission!=='granted')return
 const count=t.audit.n,old=Number(localStorage.last50||0)
 if(count<=old)return
 const reg=await navigator.serviceWorker.ready
 if(!localStorage.alerts2)return
 await reg.showNotification('FORMA 5.0 · rozliczenia demo',{body:'Rozstrzygnięte mecze: '+count+' · wynik bazy '+gain(t.accounts.A.net),tag:'forma-50'})
 localStorage.last50=String(count)
}
function graph50(a){
 if(a.curve.length<2)return '<small>Wykres pojawi się po pierwszym rozstrzygnięciu.</small>'
 const lo=Math.min(...a.curve),hi=Math.max(...a.curve)
 const y=v=>hi===lo?36:64-56*(v-lo)/(hi-lo)
 const pts=a.curve.map((v,i)=>[i*318/(a.curve.length-1)+1,y(v)].join(',')).join(' ')
 return '<svg viewBox="0 0 320 72" style="width:100%;max-height:105px" role="img" aria-label="Saldo po kolejnych rozstrzygnięciach"><path stroke="currentColor" opacity=".3" stroke-dasharray="4 4" d="M0 '+y(1000000)+'h320"/><polyline fill="none" stroke="'+(a.net<0?'#e26f69':'#18aa88')+'" stroke-width="2.5" points="'+pts+'"/></svg><small>Zakres salda '+fmt(lo)+' – '+fmt(hi)+' · linia przerywana oznacza start</small>'
}
function trialPanel50(){
 const t=robot?.trial50
 if(!t)return '<section><h2>FORMA 5.0 · test 72 h</h2><small>Oczekiwanie na pierwszy skan nowej serii.</small></section>'
 const labels={A:'Baza',B:'Prognoza ≥70%',C:'Prognoza ≥80%',D:'Prognoza ≥90%',E:'Przewaga ≥5%',F:'Przewaga ≥10%',G:'Tylko LIVE',H:'Stawka 100–300 zł',I:'AKO · 2 spotkania',J:'Wybór automatyczny'}
 const pct=v=>v==null?'—':Number(v).toLocaleString('pl',{maximumFractionDigits:2})+'%'
 const num=v=>v==null?'—':v.toFixed(4).replace('.',',')
 const idx=new Map(t.rows.map(r=>[r.id,r]))
 const ended=Date.now()>=Date.parse(t.end)
 const gap=Math.max(0,Math.floor((Math.min(Date.now(),Date.parse(t.end))-Date.parse(t.lastScan))/60000))
 const ranking=Object.entries(t.accounts).sort(([,a],[,b])=>(b.roi??-Infinity)-(a.roi??-Infinity)||a.count*-1+b.count)
 const report=(title,obj)=>'<b>'+title+'</b>'+Object.entries(obj).map(([k,v])=>line(esc(k),gain(v))).join('')
 const wallets=ranking.map(([k,a])=>{
  const n=a.wins+a.losses
  const cards=t.slips.filter(x=>x.k===k).reverse().map(x=>{
   const legs=x.legs.map(i=>idx.get(i))
   return '<div class="t42row">'+line(fmt(x.stake)+(k==='J'?' · '+esc(x.rule):''),x.ret==null?'Otwarty':x.void?'Zwrot':gain(x.ret-x.stake))+
    legs.map(r=>'<b>'+esc(r.name)+'</b><br>Typ '+esc(r.pick)+' · kurs '+esc(r.od)+' · '+pct(r.p*100)+
    '<br><small>'+esc(r.book)+' · '+esc(timestamp42(r.at))+' · '+(r.phase==='in'?'LIVE':'przed meczem')+
    '<br>Przewaga singla '+pct(r.edge*100)+' · baza '+pct(r.base*100)+' · waga korekty '+pct(r.weight*100)+
    (r.notes.length?'<br>'+esc(r.notes.join(' · ')):'')+
    (r.outcome?'<br>'+({W:'Trafiony',L:'Nietrafiony',V:'Zwrot'})[r.outcome]+' · '+esc(Array.isArray(r.result)?r.result.join(' : '):r.result??'')+' · '+esc(timestamp42(r.settled)):'')+'</small>').join('<hr>')+'</div>'
  }).join('')
  return '<details><summary style="padding:10px 0">'+k+' · '+labels[k]+'<br><small>'+gain(a.net)+' · ROI '+pct(a.roi)+' · rozstrzygnięte '+n+' · otwarte '+a.open+'</small></summary>'+
    '<div class="fundNumbers">'+[['Saldo',a.balance],['Wolne',a.free],['W grze',a.held]].map(([l,v])=>'<div><small>'+l+'</small><strong>'+fmt(v)+'</strong></div>').join('')+'</div>'+
    graph50(a)+line('Trafione / przegrane / zwroty',[a.wins,a.losses,a.void].join(' / '))+line('Trafność',pct(n?100*a.wins/n:null))+
    line('Obrót rozliczony',fmt(a.turnover))+line('Największy spadek',pct(a.drawdown))+
    (n?report('Dni rozliczeń',a.days)+report('Tygodnie ISO',a.weeks):'')+
    (cards||'<small>Brak kwalifikacji w tym wariancie.</small>')+'</details>'
 }).join('')
 const score=a=>'Baza '+num(a.base)+' · korekta '+num(a.candidate)+' · użyty '+num(a.used)
 return '<section id="trial50"><div class="between"><h2>FORMA 5.0 · 72 h</h2><b id="clock50" role="timer" style="font-variant-numeric:tabular-nums">'+clock42(t.end)+'</b></div>'+
 '<small>'+esc(timestamp42(t.start))+' – '+esc(timestamp42(t.end))+' · Warszawa<br>Demo · 10 000 zł na wariant · bez kursów modelowych</small>'+
 line('Mecze / rozstrzygnięte',t.rows.length+' / '+t.audit.n)+
 '<small>Ostatni skan '+esc(timestamp42(t.lastScan))+' · '+t.scans+' skanów</small>'+
 (ended||gap>=15?'<p class="red">'+(ended?'Odstęp od ostatniego skanu do końca':'Od ostatniego skanu')+' · '+gap+' min. '+(ended&&!t.closed?'Oczekiwanie na zapis zamknięcia.':'')+'</p>':'')+
 (t.issues.length?'<p class="red">Niepełny odczyt · '+esc(t.issues.join(', '))+'</p>':'')+
 '<h3>Ranking według ROI</h3><small>Rozwiń wariant, aby zobaczyć kupony i wykres. Wyniki 72 h są wstępne.</small>'+wallets+
 '<details><summary>Ocena prognoz i błędów</summary><p>Błąd Briera · im mniej, tym lepiej. '+score(t.audit)+'</p>'+
 line('Średnie przeszacowanie',t.audit.bias==null?'—':pct(t.audit.bias*100))+
 Object.entries(t.groups).map(([g,v])=>'<p>'+esc(g.replace('/pre/',' · przed meczem · ').replace('/in/',' · LIVE · ').replace('football','Piłka nożna').replace('tennis','Tenis'))+' · '+v.n+'<br><small>'+score(v)+'</small></p>').join('')+
 '<small>Po co najmniej 20 wynikach w grupie korekta jest wycofywana, jeśli zwiększa błąd o ponad 0,002. Przy małej próbie ligowej używana jest dyscyplina i faza meczu.</small>'+
 '<h3>Sygnały przy nietrafionych typach</h3><small>Współwystępowanie sygnałów nie przesądza o przyczynie porażki.</small>'+Object.entries(t.lossNotes).map(([label,n])=>line(esc(label),n)).join('')+
 t.rows.filter(r=>r.outcome==='L').map(r=>line(esc(r.name),esc(r.pick)+' · '+pct(100*r.p))+'<small>'+esc(r.notes.join(' · ')||'Brak dodatkowych sygnałów')+'</small>').join('')+'</details>'+
 '<details><summary>Źródła i zasady testu</summary>'+line('Betclic',esc(robot.betclicStatus||'Brak danych'))+
 Object.entries(t.books).map(([b,n])=>line(esc(b),n)).join('')+line('Bez wyniku po 6 h',t.late)+line('Przerwy ponad 15 min',t.gaps)+line('Najdłuższa przerwa',t.maxGap+' min')+
 line('Pominięte z braku środków',t.missed)+Object.entries(t.excluded).map(([k,n])=>line(esc(k),n)).join('')+
 '<p>Kupony po 100 zł. Symulacja uwzględnia 12% od stawki i 10% od całej wygranej powyżej 2 280 zł. ROI liczymy od rozstrzygniętych stawek bez zwrotów.</p>'+
 '<p>H wymaga 5% przewagi po kosztach. Stawka rośnie do 200 zł od 70% i do 300 zł od 80% przy przewadze co najmniej 10%. AKO łączy dwa mecze u tego samego źródła, przy założeniu niezależności zdarzeń.</p>'+
 '<p>J wybiera najwyższe dodatnie ROI wśród B–G po co najmniej 20 rozstrzygnięciach na wariant. Do tego czasu stosuje E. Ostatni wybór · '+esc(t.auto)+'</p><small>Portfele mogą obejmować te same mecze. Pełniejsza ocena wymaga 30 dni i co najmniej 500 rozstrzygnięć na strategię.</small></details></section>'
}
