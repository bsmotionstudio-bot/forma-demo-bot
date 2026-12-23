const seasons=new Map(), codes=['en.2','nl.1','pt.1','de.1','en.1','it.1','es.1','fr.1']
let current=codes.includes(localStorage.division)?localStorage.division:'de.1',generation=0,historyRows=[],stats=null,offline=true,stamp=0,notice='Pobieranie sezonu…'
function valid(m){
 let s=m?.score?.ft
 return typeof m?.date==='string'&&/^202[67]-\d\d-\d\d$/.test(m.date)&&Number.isFinite(Date.parse(m.date))&&new Date(m.date).toISOString().startsWith(m.date)&&[m.team1,m.team2].every(t=>typeof t==='string'&&t.trim())&&m.team1!==m.team2&&(s==null||Array.isArray(s)&&s.length===2&&s.every(x=>Number.isInteger(x)&&x>=0&&x<=99))
}
function recent(rows,t){
 let z=rows.filter(m=>m.team1===t||m.team2===t).slice(0,10),gf=0,ga=0,f=''
 for(let m of z){let [a,b]=m.score.ft;if(m.team2===t)[a,b]=[b,a];gf+=a;ga+=b;f+=a>b?'W':a===b?'R':'P'}
 return {z,gf,ga,f,attack:(gf+6)/(z.length+5),def:(ga+6)/(z.length+5)}
}
function estimate(rows,m){
 let A=recent(rows,m.team1),B=recent(rows,m.team2)
 return {A,B,n:Math.min(A.z.length,B.z.length),x:Math.min(6,(A.attack+B.def)*.55),y:Math.min(6,(B.attack+A.def)*.45)}
}
function testSeason(rows){
 let n=0,hit=0,loss=0,base=0
 for(let m of rows){
 let earlier=rows.filter(z=>z.date<m.date),e=estimate(earlier,m)
 if(e.n<3)continue
 let [a,b]=m.score.ft,k=a>b?0:a===b?1:2,p=model(e.x,e.y).p,ref=[1,1,1]
 for(let z of earlier){let [i,j]=z.score.ft;ref[i>j?0:i===j?1:2]++}
 let score=v=>v.reduce((s,x,i)=>s+(x-Number(i===k))**2,0)
 n++;hit+=Number(p.indexOf(Math.max(...p))===k);loss+=score(p);base+=score(ref.map(x=>x/(earlier.length+3)))
 }
 return {n,hit,loss,base}
}
function audit(){
 if(!stats?.n)return '<p>Za mało historii do testu modelu.</p>'
 let {n,hit,loss,base}=stats
 return '<h2>Test historyczny · '+esc(source)+' · '+n+' spotkań</h2><div class="grid">'+tile('Trafność 1X2',pc(hit/n))+tile('Brier modelu',(loss/n).toFixed(3))+tile('Brier ligi',(base/n).toFixed(3))+'</div><p>'+(loss<base?'Model miał niższy błąd niż średnia ligowa.':'Model nie pokonał średniej ligowej.')+' Każda prognoza korzysta tylko z wcześniejszych dni sezonu. Punkt odniesienia to częstość 1/X/2 z jednym dodatkowym przypadkiem na każdą opcję. Test nie mierzy rentowności.</p>'
}
function historyView(z){
 return z.map(m=>line('<small>'+esc(m.date)+'</small><br>'+esc(m.team1)+' – '+esc(m.team2),m.score.ft.join(' : '))).join('')||'<p>Brak spotkań w tym sezonie ligowym.</p>'
}
function summary(m){
 return [m.A,m.B].map((v,i)=>'<details><summary>'+esc(i?m.a:m.h)+' · '+v.z.length+' spotkań · gole '+v.gf+':'+v.ga+'</summary>'+historyView(v.z)+'</details>').join('')
}
function expired(m){return m.date<day()||!!m.time&&Date.now()>=Date.parse(m.date+'T20:30:00+01:00')}
function statusOf(m){
 let rejected=offline||db.paused||expired(m)||m.n<5||Date.now()-stamp>3600000
 return '<p class="warn">'+(rejected?'🔴 Odrzucony · '+(db.paused?'pauza':expired(m)?'termin minął lub mecz trwa':m.n<5?'mniej niż 5 występów':'brak świeżego połączenia'):'🟡 Obserwowany · brak potwierdzenia składów')+' · historia '+m.A.z.length+'/10 i '+m.B.z.length+'/10</p>'
}
function applySeason(data,label,at,stale){
 data={...data,matches:data.matches.map(m=>Array.isArray(m.score)?{...m,score:{ft:m.score}}:m)}
 if(!Array.isArray(data.matches)||!data.matches.length||!data.matches.every(valid))throw Error('format')
 let seen=new Set(),past=[],out=[],today=day()
 for(let item of data.matches){
 let m={...item}
 let id=JSON.stringify([m.date,m.team1,m.team2])
 if(seen.has(id))throw Error('duplikat')
 seen.add(id)
 if(m.score?.ft&&m.date<today)past.push(m)
 else if(!m.score?.ft&&(!m.score||!Object.keys(m.score).length)&&m.date>=today)out.push(m)
 }
 past.sort((a,b)=>b.date.localeCompare(a.date))
 let next=out.sort((a,b)=>a.date.localeCompare(b.date)).map(m=>{
 let e=estimate(past,m)
 return {...e,code:label.split(" · ")[1],h:m.team1,a:m.team2,id:label+m.date+m.team1+m.team2,t:m.date.slice(5).split('-').reverse().join('.'),time:m.confirmedTime,date:m.date,l:String(data.name||label),f:e.A.f,g:e.B.f}
 }).filter(m=>m.n>=3)
 let old=matches[sel]?.id
 seasons.set(label==='Plik JSON'?label+' '+(data.name||next[0]?.l):label,{past,next,stats:testSeason(past),at,stale})
 let parts=[...seasons.values()]
 matches=parts.flatMap(x=>x.next).sort((a,b)=>a.date.localeCompare(b.date))
 stats=Object.fromEntries(['n','hit','loss','base'].map(k=>[k,parts.reduce((a,x)=>a+x.stats[k],0)]))
 historyRows=parts.flatMap(x=>x.past);source='OpenFootball · wszystkie ligi';stamp=at;offline=parts.some(x=>x.stale)
 if(restoringMatch)sel=matches.findIndex(m=>m.id===restoringMatch)
 else {sel=matches.findIndex(m=>m.id===old);if(sel<0){sel=0;tab=0}}
 notice=(stale?'Kopia lokalna · ':'')+label+' · pobrano '+new Date(at).toLocaleString('pl-PL',{timeZone:'Europe/Warsaw'})+' · sezon 2026/27'+(!next.length?' · Brak meczów z historią min. 3 występów.':'')
 if(label==='Plik JSON')render()
}
function loadData(data){
 try{generation++;q=league='';applySeason(data,'Plik JSON',Date.now(),true);filter=5;go(0)}catch{alert('Nieprawidłowy sezon lub powtórzony mecz.')}
}
async function fetchLeague(manual=true){
 const token=++generation
 await Promise.all(codes.map(code=>fetchOne(code,token)))
 if(token!==generation)return
 notice='Wczytano '+codes.filter(c=>seasons.has('OpenFootball · '+c)).length+' / '+codes.length+' lig · '+matches.length+' spotkań'+(codes.some(c=>!seasons.has('OpenFootball · '+c))?' · brak '+codes.filter(c=>!seasons.has('OpenFootball · '+c)).join(', '):'')+(offline?' · część danych lokalnie':'')
 if(!manual&&page===9&&restoringMatch){
  if(sel>=0){restoringMatch=null;render()}
  else if($('detail'))$('detail').textContent='Nie znaleziono tego spotkania w aktualnym terminarzu.'
 }
 if(manual){q=league='';go(0)}else if(page===0&&!document.activeElement?.matches('input,textarea,select'))render()
 reconcile()
}
async function fetchOne(code,id){
 const manual=false
 let key='season2-'+code
 if(!codes.includes(code))return
 let data,at,stale=false
 try{
 let r=await fetch('https://raw.githubusercontent.com/openfootball/football.json/master/2026-27/'+code+'.json',{cache:'no-store',signal:AbortSignal.timeout(15000)})
 if(!r.ok)throw Error()
 data=await r.json();at=Date.now()
 }catch{
 stale=true
 try{({data,at}=JSON.parse(localStorage.getItem(key)))}catch{}
 }
 if(id!==generation)return
 if(page===0&&document.activeElement?.matches('textarea')){if($('state'))$('state').textContent='Odświeżanie odłożone na czas edycji.';return}
 try{
 if(manual)q=league=''
 applySeason(data,'OpenFootball · '+code,at,stale)
 current=code
 try{localStorage.division=code;if(!stale)localStorage.setItem(key,JSON.stringify({data,at}))}catch{}
 if(manual)go(0);reconcile()
 }catch{
 offline=true;notice='Nie udało się pobrać '+code+'. Brak poprawnych danych. Spróbuj ponownie w ustawieniach.';render();if(manual)alert(notice)
 }
}
function refresh(){if(!document.hidden&&!page&&tab!==4&&source!=='Plik JSON'&&!document.activeElement?.matches('input,textarea,select'))fetchLeague(false)}
setInterval(refresh,1800000)
document.addEventListener('visibilitychange',()=>{if(Date.now()-stamp>1800000)refresh()})
function reconcile(){
 if(db.paused||offline||Date.now()-stamp>3600000||!source.startsWith('OpenFootball'))return
 let changed=false
 for(let b of db.bets){
 if(!b.auto||b.ret!=null||!b.origin?.startsWith("OpenFootball")||b.demo||b.date>b.fixture||b.date===b.fixture&&!b.sts)continue
 let m=historyRows.find(m=>m.date===b.fixture&&m.team1===b.home&&m.team2===b.away)
 if(!m)continue
 let [x,y]=m.score.ft
 b.actual=x>y?0:x===y?1:2;b.result=x+':'+y;b.ret=b.side===b.actual?Math.round(b.stake*b.od*b.share/100):0;b.closed=day();b.settledAt=new Date().toISOString();changed=true
 }
 if(changed)save()
}
function trend(){
 let z='<h2>Jakość prognoz · portfel bez demo</h2>'
 for(let w of [0,1]){
 let d=i=>new Date(Date.parse(day())-86400000*i).toISOString().slice(0,10)
 let a=db.bets.filter(b=>!b.demo&&b.actual!=null&&b.closed>=d(7*w+6)&&b.closed<=d(7*w))
 z+=line((w?'Poprzednie 7 dni':'Ostatnie 7 dni')+' · '+a.length,a.length?'Brier '+(a.reduce((s,b)=>s+b.p.reduce((v,p,i)=>v+(p-Number(i===b.actual))**2,0),0)/a.length).toFixed(3):'Brak wyników')
 }
 return z
}