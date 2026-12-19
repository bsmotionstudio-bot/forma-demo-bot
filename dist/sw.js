const shell=['/desk.js','/desk.css','/feed.js','/','/index.html','/season.js','/market.js','/manifest.webmanifest','/icon180.png','/icon192.png','/icon512.png']
self.addEventListener('install',e=>e.waitUntil(caches.open('forma-060').then(c=>c.addAll(shell))))
self.addEventListener('fetch',e=>{
 const u=new URL(e.request.url)
 if(u.origin===location.origin&&shell.includes(u.pathname)&&e.request.method==='GET'){
 e.respondWith(fetch(e.request).catch(()=>caches.open('forma-060').then(c=>c.match(u.pathname))))
 }
})
