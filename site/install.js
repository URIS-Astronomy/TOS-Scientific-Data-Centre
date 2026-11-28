/* Install state and non-destructive app shell updates. */
(function(){
'use strict';
const q=id=>document.getElementById(id);
let promptEvent=null;
const standalone=()=>matchMedia('(display-mode: standalone)').matches||matchMedia('(display-mode: fullscreen)').matches||navigator.standalone===true;
function state(){const b=q('install-app'),s=q('install-status');if(!b||!s)return;b.textContent=standalone()?'App installed':promptEvent?'Install app':'Installation help';b.disabled=standalone();s.textContent=standalone()?'Standalone app session.':promptEvent?'Ready to install on this device.':'Browser has not offered installation. Use Chrome menu or check installation status below.'}
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();if(typeof e.prompt==='function'){promptEvent=e;state()}});
window.addEventListener('appinstalled',()=>{promptEvent=null;state();q('install-status').textContent='Installation completed.'});
async function diagnostic(){
 const s=q('build-status');if(!s)return;try{
 const res=await fetch(new URL('manifest.webmanifest',document.baseURI),{cache:'no-store'});if(!res.ok)throw Error('Manifest HTTP '+res.status);
 const m=await res.json();const icons=await Promise.all(m.icons.filter(x=>x.purpose==='any').map(async icon=>{
  const r=await fetch(new URL(icon.src,res.url),{cache:'no-store'});if(!r.ok)throw Error('Icon HTTP '+r.status);
  const image=await createImageBitmap(await r.blob());const size=image.width+'x'+image.height;image.close();if(size!==icon.sizes)throw Error('Incorrect icon size');return size
 }));
 let sw='not controlled yet';if(navigator.serviceWorker?.controller){sw=await new Promise(resolve=>{const ch=new MessageChannel(),t=setTimeout(()=>{ch.port1.close();resolve('old or unresponsive worker')},1500);ch.port1.onmessage=e=>{clearTimeout(t);ch.port1.close();resolve('worker '+(e.data?.build||'unknown'))};navigator.serviceWorker.controller.postMessage({type:'TOS_BUILD'},[ch.port2])})}
 s.textContent='Interface 5.7 · manifest OK · icons '+icons.join(', ')+' · '+sw+' · '+(standalone()?'installed session':promptEvent?'install prompt ready':'browser session');
 }catch(e){s.textContent='Interface 5.7 · installation check: '+e.message}
}
function setup(){const b=q('install-app');if(!b)return;
 b.onclick=async()=>{if(standalone())return;if(promptEvent){const e=promptEvent;promptEvent=null;try{await e.prompt();const r=await e.userChoice;state();q('install-status').textContent=r.outcome==='accepted'?'Installation accepted by browser.':'Installation dismissed. Use browser menu to retry.'}catch(err){state();q('install-status').textContent='Browser declined prompt. Use menu installation.'}}else{q('install-help').hidden=false;q('install-help').scrollIntoView({block:'nearest'});diagnostic()}};
 q('update-app').onclick=async()=>{q('build-status').textContent='Checking application update…';try{const r=await navigator.serviceWorker?.getRegistration();if(r)await r.update()}catch(e){}const url=new URL('./',location.href);url.searchParams.set('build','57');url.searchParams.set('refresh',String(Date.now()));location.replace(url.href)};
 q('share-app').onclick=async()=>{const url=new URL('./',location.href).href;try{if(navigator.share)await navigator.share({title:'TOS Mission Control',url});else if(navigator.clipboard){await navigator.clipboard.writeText(url);q('install-status').textContent='Application link copied.'}else q('install-status').textContent=url}catch(e){if(e.name!=='AbortError')q('install-status').textContent=url}};
 state();matchMedia('(display-mode: standalone)').addEventListener?.('change',state);navigator.serviceWorker?.addEventListener('controllerchange',diagnostic);diagnostic()
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',setup);else setup();
})();