// 通信できるときは必ず新しいものを取り、できないときだけ前回の控えを出す。船の位置（外部）は控えない
const V='gl-1',LIB='https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js',CORE=['./','drill.html','satellite.js','world.jpg','japan.jpg','night.jpg','sea.png','app.webmanifest','icon-192.png'];
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(V).then(c=>Promise.all([...CORE.map(u=>c.add(u).catch(()=>{})),fetch(LIB,{mode:'no-cors'}).then(r=>c.put(LIB,r)).catch(()=>{})])))});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n!=V&&n.startsWith('gl-')).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{
  const r=e.request,u=new URL(r.url);if(r.method!='GET')return;
  if(r.url==LIB){e.respondWith(caches.match(LIB).then(c=>c||fetch(r)));return}
  if(u.origin!=location.origin||!u.pathname.startsWith(new URL('./',location).pathname))return;
  const big=/\/(world|japan|night)\.jpg$|sea\.png$|satellite\.js$|icon-/.test(u.pathname),cam=/\/(cam|hist)\//.test(u.pathname),key=r.mode=='navigate'&&!/\/(city|drill|tdoa|osint)\.html$/.test(u.pathname)?new URL('./',location).href:u.origin+u.pathname;
  if(cam)return;                          // 写真と過去の記録は控えない（容量のため）
  const net=()=>fetch(r).then(s=>{if(s.ok&&s.status==200){const k=s.clone();caches.open(V).then(c=>c.put(key,k))}return s});
  if(big){e.respondWith(caches.match(key).then(c=>c||net()));return}
  e.respondWith(net().catch(()=>caches.match(key).then(c=>c||Response.error())));
});
