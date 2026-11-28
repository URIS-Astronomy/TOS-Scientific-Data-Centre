/* Mission control navigation */
(function(){
 const root=document.querySelector('main'), nav=document.querySelector('.mission-nav');
 let view='overview',labMounted=false;
 function show(next,restore=false){
  if(!['overview','library','lab','research','health','weather','advanced','alerts'].includes(next))return;
  if(!restore&&next!==view)history.pushState({tos:true,view:next},'',location.pathname+location.search+'#'+next);
  if(view==='advanced'&&next!=='advanced')window.TOSAdvanced?.stop();view=next;
  for(const section of root.querySelectorAll(':scope > section[data-page]'))section.hidden=!section.dataset.page.split(' ').includes(view);
  const ws=document.getElementById('research-workspace');
  if(ws){ws.hidden=view!=='research';if(view==='research')document.getElementById('research-home').hidden=true}
  for(const b of nav.querySelectorAll('button[data-view]'))b.setAttribute('aria-current',String(b.dataset.view===view));
  if(view==='lab'&&!labMounted){window.TOSScience.mount(document.getElementById('standalone-lab'));labMounted=true}
  window.scrollTo(0,0);
 }
 nav.addEventListener('click',e=>{const b=e.target.closest('button[data-view]');if(b)show(b.dataset.view)});
 document.getElementById('hero-library').onclick=()=>show('library');
 document.getElementById('research-library').onclick=()=>show('library');

 let skyPoints=[];
 const sky=document.getElementById('sky-map');
 function telemetry(data){
  const records=data.records||[],inventory=document.getElementById('source-inventory');inventory.replaceChildren();const counts=new Map();for(const r of records)counts.set(r.source,(counts.get(r.source)||0)+1);for(const name of [...new Set([...Object.keys(data.status||{}),...counts.keys()])].sort()){const row=document.createElement('button');row.type='button';row.className='inventory-row';const label=document.createElement('strong'),count=document.createElement('span'),health=document.createElement('small');label.textContent=name;count.textContent=(counts.get(name)||0).toLocaleString()+' stored records';const s=data.status?.[name];health.textContent=s?.ok?'Last check OK':s?'Last check failed':'Not checked';row.append(label,count,health);row.onclick=()=>{show('library');document.getElementById('source').value=name;document.getElementById('category').value='';document.getElementById('search').value='';document.getElementById('intent').value='all';document.getElementById('source').dispatchEvent(new Event('input'))};inventory.append(row)}if(!inventory.children.length)inventory.textContent='Awaiting published archive records.';
  const ctx=sky.getContext('2d'),w=sky.width,h=sky.height,L=44,R=w-16,T=15,B=h-32;
  ctx.fillStyle='#071321';ctx.fillRect(0,0,w,h);ctx.strokeStyle='#284052';ctx.fillStyle='#8da8bd';ctx.font='11px Arial';
  for(let k=0;k<=6;k++){let x=L+(R-L)*k/6;ctx.beginPath();ctx.moveTo(x,T);ctx.lineTo(x,B);ctx.stroke();ctx.fillText(String(360-k*60)+'°',x-12,B+18)}
  for(let k=0;k<=6;k++){let y=T+(B-T)*k/6;ctx.beginPath();ctx.moveTo(L,y);ctx.lineTo(R,y);ctx.stroke();ctx.fillText(String(90-k*30)+'°',6,y+4)}
  skyPoints=[];
  for(const r of records){if(!['JWST','HST'].includes(r.source)||String(r.data?.intentType||'').toLowerCase()==='calibration')continue;
   const a=r.data?.s_ra,d=r.data?.s_dec;if(a===null||a===undefined||d===null||d===undefined||a===''||d===''||!Number.isFinite(Number(a))||!Number.isFinite(Number(d))||Number(a)<0||Number(a)>=360||Math.abs(Number(d))>90)continue;
   let x=R-Number(a)/360*(R-L),y=T+(90-Number(d))/180*(B-T);skyPoints.push({x,y,r});ctx.fillStyle=r.source==='JWST'?'#64e5e9b0':'#aaadffb0';ctx.beginPath();ctx.arc(x,y,2.6,0,Math.PI*2);ctx.fill();
  }
  document.getElementById('sky-note').textContent=skyPoints.length+' archived science pointings • RA increases to the left • not current sky visibility';
  const recent=document.getElementById('recent-reports');recent.replaceChildren();
  const g=records.filter(r=>r.source==='GCN').sort((a,b)=>Number(b.id.split(':').pop())-Number(a.id.split(':').pop())).slice(0,5);
  for(const r of g){const b=document.createElement('button');b.type='button';b.className='report-tile';const id=document.createElement('span'),title=document.createElement('strong');id.textContent=r.id+' / '+r.category;title.textContent=r.title;b.append(id,title);b.onclick=()=>{show('research');window.TOSResearch.open(r,records,'Full report')};recent.append(b)}
  if(!g.length)recent.textContent='No GCN reports cached.';
  sky.onclick=e=>{const b=sky.getBoundingClientRect(),x=(e.clientX-b.left)*w/b.width,y=(e.clientY-b.top)*h/b.height;let best=null,min=18;for(const p of skyPoints){const d=Math.hypot(p.x-x,p.y-y);if(d<min){best=p;min=d}}if(best){show('research');window.TOSResearch.open(best.r,records)}};
 }
 document.getElementById('all-reports').onclick=()=>{show('library');const source=document.getElementById('source');source.value='GCN';document.getElementById('category').value='';document.getElementById('search').value='';document.getElementById('intent').value='all';source.dispatchEvent(new Event('input'))};

 function back(){if(view!=='overview'){history.back()}else window.TOSOps?.exit?.()}
 const initial=location.hash==='#alerts'?'alerts':'overview';history.replaceState({tos:true,view:initial},'',location.pathname+location.search+(initial==='alerts'?'#alerts':''));
 let guarded=false;document.addEventListener('pointerdown',()=>{if(!guarded){guarded=true;if(view==='overview')history.pushState({tos:true,view:'overview',guard:true},'',location.pathname+location.search+'#overview')}},{once:true,capture:true});
 window.addEventListener('popstate',e=>{const was=view;if(e.state?.tos){show(e.state.view,true);if(was==='overview'&&view==='overview'&&!e.state.guard){history.pushState({tos:true,view:'overview',guard:true},'',location.pathname+location.search+'#overview');window.TOSOps?.exit?.()}}else show('overview',true)});
 window.TOSMission={show,telemetry,back};
 show(location.hash==='#alerts'?'alerts':'overview',true);
 if(typeof data!=='undefined'&&Array.isArray(data.records))telemetry(data);
})();