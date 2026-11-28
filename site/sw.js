const CACHE='tos-shell-v62';
const BASE=new URL('./',self.registration.scope);
const SHELL=['./','./manifest.webmanifest','./tos-icon-192.png?v=60','./tos-icon-512.png?v=60','./tos-maskable-512.png?v=60','./mission.css?v=62','./science.js?v=60','./research.js?v=62','./mission.js?v=62','./celestial.js?v=62','./operations.js?v=60','./install.js?v=62','./weather.js?v=60','./network.js?v=60','./advanced.js?v=60','./alerts.js?v=61','./tos-emblem.png?v=60','./icon.svg?v=60','./science-worker.js?v=60','./science_engine.py?v=60'];
self.addEventListener('install',event=>event.waitUntil((async()=>{
 const cache=await caches.open(CACHE);
 // Fetch a coherent fresh shell; an HTTP cache must not supply a prior build.
 for(const path of SHELL){const url=new URL(path,BASE);const response=await fetch(new Request(url,{cache:'reload'}));if(!response.ok)throw Error('Shell asset unavailable: '+path);await cache.put(url,response)}
 await self.skipWaiting();
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{for(const key of await caches.keys())if(key.startsWith('tos-shell-')&&key!==CACHE)await caches.delete(key);await self.clients.claim()})()));
self.addEventListener('message',event=>{if(event.data?.type==='TOS_BUILD')event.ports[0]?.postMessage({build:'6.2'})});
self.addEventListener('fetch',event=>{
 const request=event.request,url=new URL(request.url);
 if(request.method!=='GET'||url.origin!==BASE.origin||!url.pathname.startsWith(BASE.pathname))return;
 // Never cache science data, live weather or download payloads.
 if(request.mode==='navigate'){
  event.respondWith((async()=>{try{const response=await fetch(new Request(request,{cache:'no-store'}));if(!response.ok)throw Error('HTTP '+response.status);return response}catch(e){return (await (await caches.open(CACHE)).match(BASE.href))||Response.error()}})());return;
 }
 if(SHELL.some(p=>new URL(p,BASE).href===url.href)){
  event.respondWith((async()=>{try{const response=await fetch(new Request(request,{cache:'no-store'}));if(!response.ok)throw Error('HTTP '+response.status);return response}catch(e){return (await (await caches.open(CACHE)).match(request))||Response.error()}})())
 }
});
self.addEventListener('notificationclick',event=>{event.notification.close();event.waitUntil(self.clients.openWindow(new URL('./#alerts',BASE).href))});
