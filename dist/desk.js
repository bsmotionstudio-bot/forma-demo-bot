let robot=null,problem='',view=0,period=0,newsTab=0
const all=()=>robot?.bets||[],openB=b=>b.ret==null,paid=b=>!openB(b),sumB=(bs,f)=>bs.reduce((s,b)=>s+f(b),0),cost=b=>b.stake,net=b=>b.ret-b.stake,possible=b=>Math.round(b.stake*b.od),cashB=()=>100000+sumB(all(),b=>(b.ret||0)-b.stake),gain=n=>(n>0?'+':'')+fmt(n)
const when=s=>new Date(s).toLocaleString('pl-PL',{timeZone:'Europe/Warsaw',day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'})
function stateB(){
 let out=!robot?'Bot niepołączony':robot.finished?'Test 7 dni zakończony':robot.paused?'Wstrzymano nowe zakłady':Date.now()-Date.parse(robot.updated)>1200000?'Dane opóźnione':robot.errors.length?'Niepełne dane':'Ostatni odczyt'
 return '<div class="status row wrap"><b>'+out+'</b> '+(robot?esc(when(robot.updated))+' · '+robot.offers+' ofert STS 1X2':'')+'<button class="push" onclick="pull()">Odśwież</button></div>'+(problem?'<p class="warn">'+esc(problem)+'</p>':'')+(robot?.errors.length?'<p class="warn">'+esc(robot.errors.join(' · '))+'</p>':'')
}
function cardB(b){
 if(b.legs)return '<div class="ticket"><h2>AKO · '+esc(b.book)+' × '+Number(b.od).toFixed(3)+'</h2>'+b.legs.map(l=>line(esc(l.name),['1','X','2'][l.side]+' × '+Number(l.od)+' · '+(l.actual==null?'czeka':esc(l.result)+(l.side===l.actual?' ✓':' ✕')))).join('')+line('Stawka',fmt(b.stake))+line(paid(b)?'Zwrot':'Możliwy zwrot',fmt(paid(b)?b.ret:possible(b)))+'</div>'
 const closed=paid(b),side=['1 · '+b.home,'X · Remis','2 · '+b.away][b.side]
 return '<div class="ticket"><div class="line wrap"><small>'+esc(b.kick.replace('T',' · '))+'　 '+esc(b.book||'STS')+' #'+esc(b.sts)+'</small><span class="tag '+(closed&&net(b)<0?'red':'')+'">'+(closed?esc(b.result)+'　'+gain(net(b)):'Otwarty')+'</span></div><h2>'+esc(b.name)+'</h2><p>'+esc(side)+'　·　'+pc(b.p[b.side])+'　·　kurs '+Number(b.od).toFixed(2).replace('.',',')+'</p><div class="duo">'+tile('Stawka',fmt(b.stake))+tile(closed?'Zwrot':'Możliwy zwrot',fmt(closed?b.ret:possible(b)))+'</div><small>Zapisano '+esc(when(b.at))+' · '+esc(b.version)+'</small></div>'
}
function board(){
 let a=all(),o=a.filter(openB),today=a.filter(b=>b.date===day()),done=a.filter(paid),shown=[o,done,a][view]
 return '<div class="bank"><div><small>WOLNE ŚRODKI　/　DEMO</small><strong>'+(robot?fmt(cashB()):'—')+'</strong><span>Kapitał startowy　1 000 zł</span></div><div><small>W GRZE　·　'+o.length+' OTW.</small><strong>'+(robot?fmt(sumB(o,cost)):'—')+'</strong><span>Możliwy zwrot　'+(robot?fmt(sumB(o,possible)):'—')+'</span></div><div><small>WYNIK ROZLICZONY</small><strong>'+(robot?gain(sumB(done,net)):'—')+'</strong><span>Postawiono dziś　'+(robot?fmt(sumB(today,cost)):'—')+'</span></div></div>'+stateB()+(robot?.started?'<p>Test 7 dni · start '+esc(when(robot.started))+' · '+(robot.finished?'koniec nowych wpisów':'dzień '+Math.min(7,Math.max(1,1+Math.floor((Date.now()-Date.parse(robot.started))/86400000))))+'</p>':'')+'<div class="tabs">'+buttons(['Otwarte ('+o.length+')','Rozliczone','Wszystkie'],view,'setView')+'</div><div class="tickets">'+shown.slice().reverse().map(cardB).join('')+'</div>'+(!shown.length?'<p>'+(robot?'Brak zakładów w tym widoku.':'Podłącz dziennik bota podczas instalacji. Brak danych o saldzie.')+'</p>':'')+'<p class="muted">Zwrot obejmuje stawkę i zakłada trafienie wszystkich otwartych typów. Symulacja brutto bez potrąceń. Otwarte oznacza oczekiwanie na wynik.</p>'+line('Limit pojedynczej stawki',robot&&cashB()>=100&&!robot.paused?fmt(robot.cap||1000):'—')
}
function setView(i){view=i;render()}
function setPeriod(i){period=i;render()}
function setNews(i){newsTab=i;render()}
function signals(){
 return '<h2>Sygnały zapisane przez model</h2><p>Każdy sygnał oznacza jeden wpis w portfelu demo. Model wybiera najbardziej prawdopodobne 1, X lub 2. Dostępność składów i pogody wpływa na stawkę.</p><div class="tickets">'+all().slice().reverse().map(cardB).join('')+'</div>'+(!all().length?'<p>Brak zapisanych sygnałów.</p>':'')+line('Próg modelu','55%')+line('Dzienny limit','3 zakłady')+line('Stawka','1–2% przed korektami, AKO do 5 zł')
}
function reportsB(){
 let start=i=>new Date(Date.parse(day())-i*86400000).toISOString().slice(0,10)
 function statsB(lo,hi){
 let a=all().filter(b=>b.date>=lo&&b.date<=hi),z=all().filter(b=>paid(b)&&b.closed>=lo&&b.closed<=hi)
 let turnover=sumB(z,cost),w=z.filter(b=>b.ret>0).length,singles=z.filter(b=>!b.legs)
 return '<div class="duo">'+tile('Postawiono · '+a.length,fmt(sumB(a,cost)))+tile('Zysk / strata',gain(sumB(z,net)))+tile('Trafione / rozliczone',w+' / '+z.length)+tile('Zwrot ze stawek (ROI)',turnover?pc(sumB(z,net)/turnover):'—')+'</div>'+line('Brier 1X2 · niżej znaczy lepiej',singles.length?(sumB(singles,b=>sumB(b.p.map((p,i)=>(p-Number(i===b.actual))**2),x=>x))/singles.length).toFixed(3):'—')
 }
 if(!robot)return stateB()
 let daily=''
 for(let i=0;i<7;i++){
 let d=start(i);if(robot.started&&d<robot.started.slice(0,10))continue;let a=all().filter(b=>b.date<=d),ending=100000+sumB(a,b=>(b.closed<=d?b.ret:0)-b.stake)
 daily+='<details><summary>'+d+'　·　wolne '+fmt(ending)+'</summary>'+statsB(d,d)+'</details>'
 }
 return (robot.week?'<h2>Stan po 7 dniach</h2>'+line('Dostępne',fmt(robot.week.available))+line('Otwarte stawki',fmt(robot.week.pending)):'')+'<div class="tabs">'+buttons(['Dzisiaj','7 dni','Cały test'],period,'setPeriod')+'</div>'+statsB([day(),start(6),''][period],day())+(period===1?'<h2>Poprzednie 7 dni</h2>'+statsB(start(13),start(7)):'')+'<p>Wynik według dnia rozliczenia. Stawki według dnia zapisu. Czas polski.</p><h2>Dzienne zestawienia</h2>'+daily+'<h2>Test historyczny wczytanych lig</h2>'+audit()
}
function inbox(){
 return '<div class="tabs">'+buttons(['Komunikaty','Aktualizacje'],newsTab,'setNews')+'</div>'+(newsTab?'<h2>FORMA 0.5.0</h2><p>Osobny portfel bota, historia sygnałów, stawki, dzienne raporty i porównanie tygodni. Model Poissona ma stałe parametry i aktualizuje formę na podstawie wyników. Nie trenuje się automatycznie.</p><h2>0.3.0</h2><p>Instalacja aplikacji i ręczny import kursów.</p>':stateB()+'<h2>Ostatni przegląd spotkań</h2>'+Object.entries(robot?.reasons||{}).map(([s,n])=>line(esc(s),Number(n))).join('')+'<p>Bot sprawdza ofertę STS i wyniki OpenFootball. Bez zgodnej daty, kursów i historii pomija mecz. Rozliczenie najwcześniej następnego dnia po publikacji wyniku.</p><h2>Aktywność</h2>'+all().slice().reverse().map(b=>line(esc(b.name),paid(b)?esc(b.closed)+' · '+gain(net(b)):'Otwarty · '+fmt(b.stake))).join(''))
}
async function pull(){
 try{
 if(!window.ledgerURL)throw Error('Nie skonfigurowano harmonogramu bota.')
 let r=await fetch(window.ledgerURL,{cache:'no-store',signal:AbortSignal.timeout(15000)})
 if(!r.ok)throw Error()
 let data=await r.json()
 if(!Array.isArray(data.bets)||!Date.parse(data.updated)||!data.bets.every(b=>Number.isInteger(b.stake)&&Array.isArray(b.p)&&typeof b.kick==='string'))throw Error()
 robot=data;problem=''
 }catch{problem=window.ledgerURL?'Dziennik niedostępny. Sprawdź przebieg FORMA w GitHub Actions.':'Nie skonfigurowano dziennika. Uruchom WDROZ.cmd.'}
 if([1,3,4,6,7,8,9].includes(page))render()
 else $('money').innerText=robot?fmt(cashB()):'—'
}
setInterval(()=>{if(!document.hidden)pull()},120000)
function combos(){
 return stateB()+'<p>Dwa różne mecze przed startem u jednego operatora. Kursy mnożymy. Oba typy muszą się sprawdzić.</p>'+(all().filter(b=>b.legs).reverse().map(cardB).join('')||'<p>Brak kuponów AKO.</p>')
}
function radar(live){
 let rows=(robot?.events||[]).filter(e=>!live||e.ctx.state==='in')
 return stateB()+'<p>'+esc((robot?.leagues||[]).join(' · '))+'</p>'+(live?'<p>Odczyt okresowy ESPN. Wynik może być opóźniony. Kurs przedmeczowy nie jest używany w trakcie gry.</p>':'<p>Poisson · do 10 spotkań, przewaga gospodarza, w LIVE wynik i pozostały czas. Brak składów lub pogody obniża stawkę. Próg 55% to szacunek modelu.</p>'+audit())+(!robot?.external?'<p class="warn">Brak dodatkowego źródła kursów Betclic i LIVE.</p>':'')+
 (rows.map(e=>{
 let c=e.ctx,w=c.weather
 return '<div class="ticket"><small>'+esc(e.league)+' · '+esc(c.start||'Godzina nieznana')+'</small><h2>'+esc(e.name)+'</h2>'+
 (c.score?line('LIVE · '+Number(c.minute)+' min',esc(c.score.join(' : '))):'')+
 line('Model 1 / X / 2',e.p?e.p.map(pc).join(' / '):'Brak danych')+['STS','Betclic'].map(k=>line(k,esc(e.prices[k]?.join(' / ')||'Brak kursu'))).join('')+
 '<p>'+esc(w?w.city+' · '+w.temp+' °C · '+w.wind+' km/h · '+w.rain+' mm (Open-Meteo)':'Brak danych pogodowych')+'</p>'+
 (c.lineups?'<details><summary>Składy ESPN</summary><p>'+esc(c.lineups.home.join(', '))+'</p><p>'+esc(c.lineups.away.join(', '))+'</p></details>':'Brak potwierdzonych składów')+'</div>'
 }).join('')||'<p>Brak spotkań w tym odczycie.</p>')
}
