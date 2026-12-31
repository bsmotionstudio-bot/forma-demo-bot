const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict')
const read=n=>fs.readFileSync(n,'utf8')
assert.equal(JSON.parse(read('firebase.json')).hosting.public,'dist')
for(const name of fs.readdirSync('dist')){
 assert(!fs.lstatSync('dist/'+name).isSymbolicLink())
 assert(/^[a-zA-Z0-9_-]+\.(js|css|html|png|webmanifest)$/.test(name))
 if(name.endsWith('.js'))require('child_process').execFileSync(process.execPath,['--check','dist/'+name])
}
assert(read('dist/feed.js').includes('bsmotionstudio-bot/forma-demo-bot/main/ledger.json'))
JSON.parse(read('dist/manifest.webmanifest'))
const season=url=>({name:url.split('/').pop(),matches:Array.from({length:11},(_,i)=>({date:i===10?'2027-12-01':'2026-09-'+(10+i),team1:'Alpha',team2:'Beta',score:i===10?undefined:{ft:[2,1]}}))})
let store={},session=new Map(),ctx={sessionStorage:{getItem:k=>session.get(k),setItem:(k,v)=>session.set(k,v)},matchMedia:()=>({}),innerWidth:1000,addEventListener(){},localStorage:{getItem(){},setItem(){}},window:{addEventListener(){}},document:{getElementById:n=>store[n]??={},addEventListener(){}},navigator:{},location:{},setInterval(){},console,AbortSignal,fetch:async url=>({ok:true,json:async()=>url.includes('ledger')?{updated:new Date().toISOString(),bets:[],errors:[],reasons:{},offers:0}:season(url)})}
vm.createContext(ctx)
for(let m of read('dist/index.html').matchAll(/<script([^>]*)>(.*?)<\/script>/gs)){
 if(m[1].includes('module')||m[2].startsWith('render();pull'))continue
 vm.runInContext(m[1]?read('dist/'+m[1].split('"')[1]):m[2],ctx)
}
ctx.assert=assert
vm.runInContext(`(async()=>{
 await pull();assert(robot)
 const until='2026-12-31T17:27:42+01:00'
 assert.equal(clock42(until,Date.parse(until)-72*3600000),'Pozostało 72:00:00')
 assert.equal(clock42(until,Date.parse(until)-1),'Pozostało 00:00:01')
 assert.equal(clock42(until,Date.parse(until)),'Test zakończony')
 const trialAccount={balance:1000000,free:990000,held:10000,net:0,count:1,wins:0,losses:0,open:1,void:0,roi:null}
 robot.trial42={accounts:{0:trialAccount,70:trialAccount,80:trialAccount,90:trialAccount},history:{n:0},audit:{n:0},rows:[{name:'A < B',pick:'B',book:'Demo',od:1.2,base:.8,candidate:.91,prob:.91,notes:[],levels:[0,70,80,90]}]}
 for(const level of [0,70,80,90]){
   level42=level
   const panel=personal()
   assert(panel.includes('A &#60; B')&&panel.includes('Otwarty')&&panel.includes('switch42('+level+')'))
 }
 robot.trial42.rows[0].ret=10000
 robot.trial42.rows[0].void=true
 assert(trialPanel42().includes('Zwrot'))
 level42=0
 robot.trial43={start:until,lastScan:until,issues:[],maxGap:0,scans:1,accounts:Object.fromEntries(['base','value','70','80','90','model','betclic'].map(k=>[k,trialAccount])),rows:[{name:'A < B',pick:'B',book:'Demo',od:1.3,prob:.8,edge:.04,at:until,levels:['base','80']}]}
 assert(personal().includes('test rentowności')&&trialPanel43().includes('A &#60; B')&&trialPanel43().includes('Otwarty'))
 const demo50={...trialAccount,turnover:0,curve:[1000000,990000],drawdown:1,days:{},weeks:{}}
 robot.trial50={start:until,end:until,first:until,lastScan:until,scans:1,maxGap:0,gaps:0,closed:false,issues:[],groups:{},books:{},audit:{n:0},excluded:{},lossNotes:{},late:0,auto:'E',missed:0,accounts:Object.fromEntries([...'ABCDEFGHIJ'].map(k=>[k,demo50])),rows:[{...robot.trial43.rows[0],id:'abc',notes:[],base:.8,p:.8,weight:.5}],slips:[{k:'A',legs:['abc'],stake:10000}]}
 assert(trialPanel50().includes('A &#60; B')&&trialPanel50().includes('Ranking według ROI')&&trialPanel50().includes('clock50')&&trialPanel50().includes('polyline'))
 delete robot.trial50
 delete robot.trial43
 delete robot.trial42
 const before=robot
 robot.lab={account:{value:1000000,held:0},tickets:[],samples:0,finished:0,trials:0}
 robot.finished=true;robot.ends='2026-12-24T23:45:00+01:00';robot.periods=[{n:9}]
 assert(lab3(false).includes('Tryb ciągły')&&!lab3(false).includes('KONIEC TESTU'))
 robot.paused=true;assert(lab3(false).includes('Pauza'))
 delete robot.lab;delete robot.finished;delete robot.ends;delete robot.periods;delete robot.paused
 const now=Date.now(),iso=ms=>new Date(now-ms).toISOString()
 const card={home:'Test A',away:'Test B',name:'Test A – Test B',side:0,at:iso(90000000),kick:iso(90000000),od:2,stake:10000}
 robot={bets:[{...card,ret:20000,settledAt:iso(86399900)},{...card,ret:0,settledAt:iso(86400000)}],nba:{events:[],bets:[{...card,teams:['NBA A','NBA B']}]}}
 assert(recentlyClosed(robot.bets[0],now)&&!recentlyClosed(robot.bets[1],now))
 assert(personal().includes('NBA A')&&!personal().includes('lostBet'))
 assert(sportBoard(true).includes('lostBet')&&sportBoard(true).includes('wonBet'))
 assert(!sportBoard(true).includes('NBA A'))
 for(const s of addedSports){
  const summary={count:0,hits:0,brier:null}
  const b={...card,teams:['A demo','B demo'],id:s.id+'1',league:s.short}
  robot[s.id]={bets:[b],latest:[],events:[],count:100,updated:iso(0),predicted:1,errors:[],test:summary,stats:{bet:summary,noBet:summary}}
  go(s.page);assert($('app').innerHTML.includes(s.title))
  selectSport(s.id);go(1);assert($('app').innerHTML.includes('A demo'))
  Object.assign(b,{ret:20000,result:[1,0],settledAt:iso(0)})
  go(11);assert($('app').innerHTML.includes('wonBet'))
  delete robot[s.id]
 }
 selectSport('all')
 robot.cs2={updated:iso(0),events:[],errors:[],bets:[{...card,slug:'a-vs-b',teams:['CS A','CS B'],book:'Test',quoted:iso(0)}]}
 assert(personal().includes('CS A')&&personal().includes('cs2odds.com/matches/a-vs-b'))
 go(12);assert($('app').innerHTML.includes('CS B'))
 Object.assign(robot.cs2.bets[0],{ret:0,settledAt:iso(0),result:[0,2]})
 selectSport('cs2');assert(sportBoard(true).includes('CS A')&&!sportBoard(true).includes('Test A'))
 selectSport('all')
 robot.portfolio={free:869150,held:130000,open:13,closed:9,profit:-850,equity:999150,initial:1000000,updated:iso(0)}
 assert(personal().includes(fmt(869150))&&personal().includes(gain(-850))&&personal().includes('Otwarte kupony · 13'))
 assert(!sportBoard(true).includes('fundNumbers'))
 go(11);selectSport('nba')
 page=1;sportFilter='all';restoreScreen()
 assert.equal(page,11);assert.equal(sportFilter,'nba')
 go(0);q='United';league='en.1';changeFilter(3)
 page=1;filter=0;q=league='';restoreScreen()
 assert.equal(page,0);assert.equal(filter,3);assert.equal(q,'United');assert.equal(league,'en.1')
 go(8);setView(2);changeKind(1)
 page=1;view=kind=0;restoreScreen()
 assert.equal(page,8);assert.equal(view,2);assert.equal(kind,1)
 sportFilter='all';q=league='';filter=kind=view=0;go(1)
 robot=before
 robot.dashboard={account:{equity:100000,reserve:25000,available:75000},days:{'2026-12-19':{placed:0,won:0,lost:0,refund:0,net:0,turnover:0,returned:0,equity:100000,forecasts:0,hits:0}},groups:{AKO:{n:1,won:0,net:-10000,staked:10000}},issues:[],drawdown:0}
 go(3);assert($('app').innerHTML.includes('Raporty dzienne'))
 assert(research2({profile:{teams:[null,null],h2h:[0,0,0]},ctx:{home:'A',away:'B'}}).includes('Brak historii'))
let ev={ctx:{state:'in',home:'A',away:'B',minute:65,score:[2,1]},metrics:{liveEdge:[.03,-.02,-.01]},prices:{Betclic:[1.5,4,6]},quoted:new Date().toISOString()}
assert(livePanel(ev).includes('+3,0 p.p.'))
ev.quoted=new Date(Date.now()-61000).toISOString()
assert(!freshOdds(ev))
ev.quoted=new Date(Date.now()+61000).toISOString()
assert(!freshOdds(ev))

 await fetchLeague(false)
 if(matches.length){openMatch(0);switchTab(2);const original=matches[sel].id;page=1;tab=0;restoreScreen();assert.equal(restoringMatch,original);await fetchLeague(false);assert.equal(matches[sel].id,original);assert.equal(page,9);assert.equal(tab,2)}
 assert.equal(seasons.size,codes.length)
 for(let i of [1,0,7,8,3,5,2,9,10,11,12,13,14,15])go(i)
 go(16);assert($('app').innerHTML.includes("Rozwój AI"));page=1;restoreScreen();assert.equal(page,16)
 robot.errors=['STS · HTTPError']
 for(let i of [1,0,7,8,3]){
  go(i)
  assert(!$('app').innerHTML.includes('HTTPError'))
  assert.equal(($('nav').innerHTML.match(/<button/g)||[]).length,6)
 }
 go(5);assert(!$('app').innerHTML.includes('HTTPError') && $('app').innerHTML.includes('Nie udało się pobrać danych'))
 await fetchLeague(true)
 assert.equal(seasons.size,codes.length)
 console.log('OK: wszystkie ligi i widoki')
})()`,ctx).catch(e=>{console.error(e);process.exitCode=1})

