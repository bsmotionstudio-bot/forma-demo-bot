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
const ctx=vm.createContext({})
vm.runInContext(read('dist/desk.js'),ctx)
assert(read('dist/index.html').includes('id="clock50"'))
assert(!/trial4\d/.test(read('dist/desk.js')))
const t=JSON.parse(read('ledger.json')).trial50
const end=Date.parse(t.end)
assert.equal(ctx.clock42(t.end,end-72*3600000),'Pozostało 72:00:00')
assert.equal(ctx.clock42(t.end,end-1),'Pozostało 00:00:01')
assert.equal(ctx.clock42(t.end,end),'Test zakończony')
ctx.t=t
for(const key of Object.keys(t.accounts)){
 ctx.k=key
 const a=t.accounts[key]
 for(const closed of [true,false]){
  ctx.done=closed
  const html=vm.runInContext('key=k;closed=done;view(t)',ctx)
  assert(!/NaN|undefined|Invalid Date/.test(html))
  assert(html.includes('class="wallet"')&&html.includes('data-id="report"'))
  assert.equal((html.match(/<details/g)||[]).length-1,closed?a.count-a.open:a.open)
 }
}
assert(!read('dist/index.html').includes('<nav'))
assert.equal(vm.runInContext("esc('<b>')",ctx),'&#60;b&#62;')
console.log('OK · widoki 5.0, kupony i timer')
const sample={slips:[{k:'A',stake:100,ret:180,legs:['a']},{k:'A',stake:100,ret:0,legs:['b']},{k:'B',stake:100,ret:180,legs:['a']},{k:'A',stake:100,legs:['c']}]}
const summary=ctx.settlements(sample,'A',new Set())
assert.equal(summary.profit,80)
assert.equal(summary.net,-20)
assert.equal(ctx.settlements(sample,'A',new Set(summary.ids)).wins.length,0)
assert.equal((ctx.view(t).match(/data-key=/g)||[]).length,10)
