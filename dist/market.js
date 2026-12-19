let installEvent
if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js').catch(console.warn)
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();installEvent=e})
window.addEventListener('appinstalled',()=>{$('install').hidden=true})
if(matchMedia('(display-mode: standalone)').matches||navigator.standalone)$('install').hidden=true
async function installApp(){
 if(installEvent){let e=installEvent;installEvent=null;await e.prompt();return}
 alert('iPhone lub iPad — Safari → Udostępnij → Do ekranu początkowego → Otwórz jako aplikację.\nAndroid — Chrome → ⋮ → Dodaj do ekranu głównego → Zainstaluj.\nKomputer — Chrome lub Edge → wybierz ikonę instalacji w pasku adresu. Jeśli jej nie ma, sprawdź menu przeglądarki.')
}
function panel(){return ''}
function entry(){return '<p>Wybierz spotkanie w zakładce Start, aby zapisać własną symulację.</p>'}
function manualBet(event){
 event.preventDefault()
 let form=event.target,data=new FormData(form),od=Number(String(data.get('price')).replace(',','.')),stake=Math.round(Number(data.get('amount'))*100)
 let e=todayEvents().find(x=>x.name===data.get('match')&&x.league===data.get('league'))
 let now=new Date().toLocaleTimeString('pl-PL',{hourCycle:'h23',hour:'2-digit',minute:'2-digit',timeZone:'Europe/Warsaw'})
 if(!e?.p||e.ctx.state!=='pre'||!e.ctx.start||e.ctx.start<=now||db.paused)return alert('Ten mecz nie jest dostępny do symulacji.')
 if(!(od>1&&od<1000&&stake>=100&&stake<=balance()))return alert('Sprawdź kurs, stawkę i dostępne saldo.')
 if(db.bets.some(b=>b.fixture===day()&&b.name===e.name))return alert('Ten mecz jest już zapisany.')
 const b={name:e.name,book:'Betclic',home:e.ctx.home,away:e.ctx.away,date:day(),fixture:day(),league:e.league,side:Number(data.get('side')),od,stake,share:100,p:e.p,at:new Date().toISOString()}
 db.bets.push(b)
 try{localStorage.forma=JSON.stringify(db)}catch{db.bets.pop();return alert('Nie udało się zapisać wpisu na telefonie.')}
 go(2)
}
