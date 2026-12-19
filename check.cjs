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
let store={},ctx={matchMedia:()=>({}),innerWidth:1000,addEventListener(){},localStorage:{getItem(){},setItem(){}},window:{addEventListener(){}},document:{getElementById:n=>store[n]??={},addEventListener(){}},navigator:{},location:{},setInterval(){},console,AbortSignal,fetch:async url=>({ok:true,json:async()=>url.includes('ledger')?{updated:new Date().toISOString(),bets:[],errors:[],reasons:{},offers:0}:season(url)})}
vm.createContext(ctx)
for(let m of read('dist/index.html').matchAll(/<script([^>]*)>(.*?)<\/script>/gs)){
 if(m[1].includes('module')||m[2].startsWith('render();pull'))continue
 vm.runInContext(m[1]?read('dist/'+m[1].split('"')[1]):m[2],ctx)
}
ctx.assert=assert
vm.runInContext(`(async()=>{
 await pull();assert(robot)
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
 assert.equal(seasons.size,codes.length)
 for(let i of [1,0,7,8,3,5,2,9])go(i)
 robot.errors=['STS · HTTPError']
 for(let i of [1,0,7,8,3]){
  go(i)
  assert(!$('app').innerHTML.includes('HTTPError'))
  assert.equal(($('nav').innerHTML.match(/<button/g)||[]).length,4)
 }
 go(5);assert($('app').innerHTML.includes('HTTPError'))
 await fetchLeague(true)
 assert.equal(seasons.size,codes.length)
 console.log('OK: wszystkie ligi i widoki')
})()`,ctx).catch(e=>{console.error(e);process.exitCode=1})

