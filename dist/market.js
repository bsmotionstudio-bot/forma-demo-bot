let installEvent
if('serviceWorker' in navigator)navigator.serviceWorker.register('/sw.js').catch(console.warn)
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();installEvent=e})
window.addEventListener('appinstalled',()=>{$('install').hidden=true})
if(matchMedia('(display-mode: standalone)').matches||navigator.standalone)$('install').hidden=true
async function installApp(){
 if(installEvent){let e=installEvent;installEvent=null;await e.prompt();return}
 alert('iPhone lub iPad — Safari → Udostępnij → Do ekranu początkowego → Otwórz jako aplikację.\nAndroid — Chrome → ⋮ → Dodaj do ekranu głównego → Zainstaluj.\nKomputer — Chrome lub Edge → wybierz ikonę instalacji w pasku adresu. Jeśli jej nie ma, sprawdź menu przeglądarki.')
}
const offer='https://www.sts.pl/userdata/files/pdf/oferta-dzisiaj-www.pdf'
function panel(m){
 if(m.time)return '<p class="warn">Archiwum STS · 18.12.2026 · nr 3318<br>1　1,35　　 X　6,00　　 2　7,50<br>Oferta przedmeczowa · bez wpisu w portfelu</p>'
 return '<p>Porównaj z <a target="_blank" rel="noopener" href="https://www.flashscore.pl/pilka-nozna/">Flashscore</a> i skopiuj wiersz 1 X 2 z <a target="_blank" rel="noopener" href="'+offer+'">dzisiejszej oferty STS (PDF)</a>.</p>'
}
function localTime(){return new Date().toLocaleTimeString('pl-PL',{hour:'2-digit',minute:'2-digit',hourCycle:'h23',timeZone:'Europe/Warsaw'})}
function readOffer(s){
 let r=s.trim().replace(/\s+/g,' ').replace(/,/g,'.').match(/^(\d+) (.+?) ((?:\d+\.\d{1,3} ){3,6})([012]\d:[0-5]\d)$/)
 if(!r||+r[4].slice(0,2)>23)throw Error('Skopiuj pełny wiersz z numerem, nazwami zespołów, kursami i godziną.')
 let odds=r[3].trim().split(' ').map(Number).slice(0,3)
 if(!odds.every(x=>x>1&&x<=1000)||! / [-–] /.test(r[2]))throw Error('Sprawdź wiersz rynku 1 X 2.')
 return {name:r[2],odds,time:r[4],number:r[1]}
}
function entry(){
 return '<form onsubmit="simulate(event)"><label>Wiersz 1 X 2 z STS<textarea id="sts" required placeholder="Numer, drużyny, kursy i godzina"></textarea></label><p><label>Link do meczu na Flashscore<input id="fsurl" type="url" required placeholder="https://www.flashscore.pl/mecz/…"></label></p><label>Termin z Flashscore · czas polski <input id="kick" type="datetime-local" required></label><p><label><input id="agree" type="checkbox" required> Sprawdziłem drużyny, ich kolejność, dzień i aktualne kursy STS. Mecz jeszcze się nie rozpoczął.</label></p><p>Test modelu · wybór najwyższego prawdopodobieństwa 1X2. Stawka 1% salda, maks. 10 zł. Zwrot brutto bez potrąceń.</p><button class="primary">Oblicz i sprawdź typ</button></form>'
}
function simulate(e){
 e.preventDefault()
 try{
 let m=matches[sel],r=readOffer($('sts').value),url=new URL($('fsurl').value),kick=$('kick').value
 if(url.protocol!=='https:'||!['flashscore.pl','www.flashscore.pl'].includes(url.hostname)||!/^\/(mecz|match)\/.+/.test(url.pathname))throw Error('Podaj link do konkretnego meczu na Flashscore.pl.')
 if(kick!==m.date+'T'+r.time||m.date!==day())throw Error('Data musi odpowiadać dzisiejszej ofercie STS i terminarzowi. Sprawdź również godzinę.')
 let p=model(m.x,m.y).p,side=p.indexOf(Math.max(...p))
 if(localTime()>=r.time||expired(m))throw Error('Termin minął. Wpis zablokowany.')
 if(!confirm(m.h+' – '+m.a+'\nSTS '+r.number+' · '+r.name+' · '+r.time+'\nTyp '+['1','X','2'][side]+' · '+pc(p[side])+' · kurs '+r.odds[side]+'\nZapisać wirtualnie?'))return
 if(navigator.onLine===false||localTime()>=r.time||m.date!==day()||expired(m)||offline||db.paused||Date.now()-stamp>3600000||balance()<100||matches[sel]!==m||db.bets.some(b=>b.id===m.id||b.fixture===m.date&&b.sts===r.number))throw Error('Wpis zablokowany. Sprawdź godzinę, historię, pauzę i świeżość danych.')
 db.bets.push({auto:true,fixture:m.date,home:m.h,away:m.a,origin:source,id:m.id,name:m.h+' – '+m.a,p,side,od:r.odds[side],share:100,stake:Math.min(1000,Math.floor(balance()/100)),date:day(),at:new Date().toISOString(),demo:false,sts:r.number,kick,flash:url.origin+url.pathname,odds:r.odds})
 page=2;save()
 }catch(err){alert(err.message)}
}
