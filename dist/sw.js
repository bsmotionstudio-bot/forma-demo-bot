const key='forma-340',shell=['/','/index.html','/desk.js','/desk.css','/feed.js','/season.js','/market.js','/manifest.webmanifest','/icon180.png','/icon192.png','/icon512.png']
self.addEventListener('install',e=>e.waitUntil(caches.open(key).then(c=>c.addAll(shell.map(x=>new Request(x,{cache:'reload'})))).then(()=>self.skipWaiting())))
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>/^forma-\d+$/.test(k)&&k!==key).map(k=>caches.delete(k)))).then(()=>clients.claim())))
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url)
 if(u.origin!==location.origin||!shell.includes(u.pathname)||e.request.method!=='GET')return
 e.respondWith(fetch(e.request,{cache:'no-cache'}).then(r=>{if(!r.ok)throw Error();return r}).catch(()=>caches.open(key).then(c=>c.match(u.pathname))))
})

self.addEventListener('notificationclick',event=>{
 event.notification.close()
 event.waitUntil(self.clients.matchAll({type:'window'}).then(list=>list.length?list[0].focus():self.clients.openWindow('/')))
})
