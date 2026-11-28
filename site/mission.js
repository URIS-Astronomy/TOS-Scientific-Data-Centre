/* Mission control navigation */
(function(){
 const root=document.querySelector('main'), nav=document.querySelector('.mission-nav');
 let view='overview',labMounted=false;
 function show(next){
  if(!['overview','library','lab','research','health'].includes(next))return;
  view=next;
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
 window.TOSMission={show};
 show('overview');
})();