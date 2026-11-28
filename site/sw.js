const CACHE='tos-shell-v55';
const BASE=new URL('./',self.registration.scope);
const SHELL=['./','./manifest.webmanifest','./tos-icon-192.png?v=55','./tos-icon-512.png?v=55','./tos-maskable-512.png?v=55','./mission.css?v=55','./science.js?v=55','./research.js?v=55','./mission.js?v=55','./celestial.js?v=55','./operations.js?v=55','./install.js?v=55','./weather.js?v=55','./tos-emblem.png?v=55','./icon.svg?v=55','./science-worker.js?v=55','./science_engine.py?v=55'];
self.addEventListener('install',event=>event.waitUntil((async()=>{
 const cache=await caches.open(CACHE);
 // Fetch a coherent fresh shell; an HTTP cache must not supply a prior build.
 for(const path of SHELL){const url=new URL(path,BASE);const response=await fetch(new Request(url,{cache:'reload'}));if(!response.ok)throw Error('Shell asset unavailable: '+path);await cache.put(url,response)}
 await self.skipWaiting();
})()));
self.addEventListener('activate',event=>event.waitUntil((async()=>{for(const key of await caches.keys())if(key.startsWith('tos-shell-')&&key!==CACHE)await caches.delete(key);await self.clients.claim()})()));
self.addEventListener('message',event=>{if(event.data?.type==='TOS_BUILD')event.ports[0]?.postMessage({build:'5.5'})});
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