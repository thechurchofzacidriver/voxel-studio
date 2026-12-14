/* offline shell: network first for our own files, cache first for versioned CDN fonts */
const V='voxel-v17',SHELL=['./','index.html','game/stage-loader.mjs','stage-tools/geometry-package.mjs','studio.html','story.html','dance.html','manifest.webmanifest','icons/icon-192.png'];
self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting())));
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n!==V&&n.startsWith('voxel-')).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
 const r=e.request,u=new URL(r.url),own=u.origin===location.origin;
 if(r.method!=='GET'||(!own&&u.hostname!=='cdn.jsdelivr.net'))return;
 const save=res=>{if(res.ok){const c=res.clone();caches.open(V).then(x=>x.put(r,c));}return res;};
 e.respondWith(own?fetch(r).then(save).catch(()=>caches.match(r,{ignoreSearch:true}))
  :caches.match(r).then(h=>h||fetch(r).then(save)));
});
