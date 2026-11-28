/* Browser install prompt, share and installed-state detection. */
(function(){
'use strict';
const q=id=>document.getElementById(id);
let promptEvent=null;
const installed=()=>matchMedia('(display-mode: standalone)').matches||matchMedia('(display-mode: fullscreen)').matches||navigator.standalone===true;
function state(){const b=q('install-app'),s=q('install-status');if(!b||!s)return;b.textContent=installed()?'App installed':'Install app';b.disabled=installed();s.textContent=installed()?'Standalone app session.':promptEvent?'Ready to install on this device.':'Browser install menu is available on supported devices; automatic prompt may not appear.'}
window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();promptEvent=e;state()});
window.addEventListener('appinstalled',()=>{promptEvent=null;state();q('install-status').textContent='Installation completed.'});
function setup(){const b=q('install-app');if(!b)return;b.onclick=async()=>{if(installed())return;if(promptEvent){const e=promptEvent;promptEvent=null;try{await e.prompt();const r=await e.userChoice;state();q('install-status').textContent=r.outcome==='accepted'?'Installation accepted by browser.':'Installation dismissed. Use browser menu to retry.'}catch(err){state();q('install-status').textContent='Browser declined prompt. Use menu installation.'}}else{q('install-help').hidden=false;q('install-help').scrollIntoView({block:'nearest'})}};q('share-app').onclick=async()=>{const url=new URL('./',location.href).href;try{if(navigator.share)await navigator.share({title:'TOS Mission Control',url});else if(navigator.clipboard){await navigator.clipboard.writeText(url);q('install-status').textContent='Application link copied.'}else q('install-status').textContent=url}catch(e){if(e.name!=='AbortError')q('install-status').textContent=url}};state();matchMedia('(display-mode: standalone)').addEventListener?.('change',state)}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',setup);else setup();
})();