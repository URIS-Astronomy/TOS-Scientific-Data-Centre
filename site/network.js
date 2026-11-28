/* Status-driven visualization of public archive polling, not spacecraft telemetry. */
(function(){
'use strict';
const E=(t,s,c)=>{const e=document.createElement(t);if(s!=null)e.textContent=s;if(c)e.className=c;return e};
const S=(t,attrs={})=>{const e=document.createElementNS('http://www.w3.org/2000/svg',t);for(const [k,v] of Object.entries(attrs))e.setAttribute(k,v);return e};
const sources=[['JWST','Infrared telescope',60],['HST','Optical / UV telescope',60],['GCN','Transient reports',15],['Exoplanet Archive','Planet catalogue',360],['JPL CAD','Predicted approaches',360],['NOAA GOES','Solar X-ray flares',30],['GWOSC','Gravitational wave catalogue',360]];
const archives=[
 ['NASA HEASARC','X-ray and gamma-ray data; Swift, Fermi, Chandra, AstroSat','https://heasarc.gsfc.nasa.gov/'],
 ['ESA ESASky','Multi-wavelength sky images and public observations','https://sky.esa.int/'],
 ['ESA Gaia Archive','Astrometry, parallax, stellar parameters','https://gea.esac.esa.int/archive/'],
 ['CDS SIMBAD','Object identification, cross-identifications and bibliography','https://simbad.cds.unistra.fr/simbad/'],
 ['CDS VizieR','Published catalogues and tables','https://vizier.cds.unistra.fr/'],
 ['Aladin','Sky survey visual comparison','https://aladin.cds.unistra.fr/'],
 ['AAVSO','Variable-star measurements and light curves','https://www.aavso.org/data-access'],
 ['IAU TNS','Transient candidates and classifications','https://www.wis-tns.org/'],
 ['ESO Science Archive','Optical/infrared spectroscopy and imaging','https://archive.eso.org/'],
 ['ALMA Science Archive','Radio/submillimetre images and spectral cubes','https://almascience.eso.org/aq/'],
 ['NASA IRSA','Infrared survey data','https://irsa.ipac.caltech.edu/'],
 ['NASA NED','Extragalactic object information','https://ned.ipac.caltech.edu/'],
 ['NASA PDS','Planetary mission data','https://pds.nasa.gov/'],
 ['NASA ADS','Literature and citation research','https://ui.adsabs.harvard.edu/'],
 ['arXiv astro-ph','Preprints; not necessarily peer reviewed','https://arxiv.org/list/astro-ph/recent'],
 ['NASA DSN Now','Official ground-station communications display','https://eyes.nasa.gov/apps/dsn-now/']
];
const root=document.getElementById('archive-network');if(!root)return;
root.append(E('span','GLOBAL ARCHIVE OPERATIONS','eyebrow'),E('h3','Scientific data network'),E('p','Animated public-archive collection status. Not telescope pointing, actual radio transmission or instrument telemetry.','muted'));
const svg=S('svg',{viewBox:'0 0 1000 480',role:'img','aria-label':'Illustrated archive collection network simulation'});svg.classList.add('network-svg');
const center=[500,240],defs=S('defs');
function gradient(id,colors){const g=S('radialGradient',{id});colors.forEach(([offset,color,opacity])=>g.append(S('stop',{offset,'stop-color':color,'stop-opacity':opacity})));defs.append(g)}
gradient('coreGlow',[['0%','#2de5fc',.85],['45%','#1677b7',.65],['100%','#03213e',0]]);
gradient('nebulaV',[['0%','#9150cc',.66],['40%','#553aa0',.38],['100%','#0a1529',0]]);
gradient('nebulaB',[['0%','#286cba',.65],['55%','#165379',.3],['100%','#071320',0]]);
gradient('planet',[['0%','#4994bd',1],['65%','#193b6a',1],['100%','#020b1a',1]]);
gradient('galaxy',[['0%','#fff1d4',1],['28%','#e4a2c7',.8],['100%','#416bb9',0]]);
const filter=S('filter',{id:'glow',x:'-80%',y:'-80%',width:'260%',height:'260%'});filter.append(S('feGaussianBlur',{stdDeviation:4,result:'blur'}));const merge=S('feMerge');merge.append(S('feMergeNode',{in:'blur'}),S('feMergeNode',{in:'SourceGraphic'}));filter.append(merge);defs.append(filter);svg.append(defs,S('rect',{width:1000,height:480,fill:'#040c1b'}));
for(const [x,y,rx,ry,id] of [[110,90,340,155,'nebulaV'],[900,310,290,210,'nebulaB'],[530,60,270,140,'nebulaB'],[100,450,230,180,'nebulaB']])svg.append(S('ellipse',{cx:x,cy:y,rx,ry,fill:'url(#'+id+')'}));
for(let i=0;i<530;i++){const x=(i*137.517)%1000,y=(i*73.927+i*i*.013)%480;svg.append(S('circle',{cx:x,cy:y,r:i%41===0?1.9:i%7===0?1.1:.48,fill:i%4===0?'#91c9ff':'#edf7ff',opacity:.24+(i%9)/13}))}
const galaxy=S('g',{transform:'translate(895 64) rotate(-28)'});for(let i=0;i<14;i++)galaxy.append(S('ellipse',{rx:18+i*5,ry:5+i*2,fill:'none',stroke:i%2?'#9298ef':'#eac2da',opacity:.18,transform:'rotate('+i*11+')'}));galaxy.append(S('ellipse',{rx:65,ry:29,fill:'url(#galaxy)'}));svg.append(galaxy);
for(const [x,y,r] of [[-35,360,145],[1028,405,130]]){svg.append(S('circle',{cx:x,cy:y,r,fill:'url(#planet)',stroke:'#72bfe9','stroke-width':1.7}),S('path',{d:'M'+(x-r)+' '+y+' Q'+x+' '+(y-r*.55)+' '+(x+r)+' '+y,fill:'none',stroke:'#6ca0c6',opacity:.2,'stroke-width':10}))}
for(const r of [90,150,215,290])svg.append(S('ellipse',{cx:500,cy:240,rx:r*1.37,ry:r*.66,fill:'none',stroke:'#398aad','stroke-dasharray':'3 9',opacity:.45}));
const nodes=[],positions=[[500,68],[735,116],[795,275],[670,395],[330,395],[205,275],[265,116]];
function icon(group,i){const g=S('g',{transform:'translate(-24 -24)',stroke:'#d7f3ff','stroke-width':1.5,'stroke-linejoin':'round',fill:'none'});
const p=(d,fill='none',stroke='#d7f3ff')=>g.append(S('path',{d,fill,stroke}));
if(i===0){for(const [x,y] of [[24,12],[14,18],[34,18],[14,30],[34,30],[24,36],[24,24]])g.append(S('polygon',{points:Array.from({length:6},(_,j)=>[x+6*Math.cos(j*Math.PI/3),y+6*Math.sin(j*Math.PI/3)].join(',')).join(' '),fill:'#eac05a',stroke:'#705019'}));p('M7 39L40 39L32 46H15Z','#487d9a')}
else if(i===1){p('M13 13L33 8L41 23L21 30Z','#a0bed1');p('M18 20L5 22L1 10L14 8ZM34 26L47 22L48 34L37 38Z','#2169a8');p('M22 29L26 39L35 36')}
else if(i===2||i===4){p('M5 8Q8 34 33 32L38 18Z','#a9c8d9');p('M22 25L34 10M22 25L24 42M13 43H35');for(let k=0;k<2;k++)p('M'+(33+k*4)+' '+(3-k*3)+'Q'+(46+k*4)+' '+(8-k*2)+' '+(44+k*4)+' '+(21+k*2),'none','#65e5ec')}
else if(i===3){for(let j=0;j<3;j++){g.append(S('ellipse',{cx:20,cy:10+j*10,rx:13,ry:5,fill:'#265b82'}));p('M7 '+(10+j*10)+'V'+(17+j*10)+'Q20 '+(25+j*10)+' 33 '+(17+j*10)+'V'+(10+j*10))}g.append(S('circle',{cx:37,cy:34,r:9,fill:'#c28c52'}))}
else if(i===5){p('M18 14H30V34H18Z','#d0aa60');p('M3 17H17V30H3ZM31 17H46V30H31Z','#276fa8');p('M5 23H16M10 17V30M32 23H45M38 17V30M24 14V6M20 6H28')}
else{for(let j=0;j<3;j++)g.append(S('ellipse',{cx:24,cy:24,rx:11+j*6,ry:6+j*5,transform:'rotate('+(-35+j*12)+' 24 24)',stroke:'#9fa5ff',opacity:.8}));p('M2 24H13L17 15L22 33L28 9L33 28L38 24H46','none','#b9b5ff')}
group.append(g)}
sources.forEach(([name,kind,interval],i)=>{const [x,y]=positions[i],d='M'+x+' '+y+' Q'+((x+500)/2+(y-240)*.25)+' '+((y+240)/2) +' 500 240';const path=S('path',{d,fill:'none',stroke:'#23475e','stroke-width':5,opacity:.5}),line=S('path',{d,fill:'none',stroke:'#52697f','stroke-width':2});svg.append(path,line);const group=S('g',{transform:'translate('+x+' '+y+')',tabindex:0,role:'button','aria-label':'View '+name+' records'});group.classList.add('network-node');const halo=S('ellipse',{cy:28,rx:49,ry:12,fill:'#082a43',stroke:'#32c4de',opacity:.85}),dot=S('circle',{r:34,fill:'#102f46',stroke:'#7794a5','stroke-width':2});group.append(halo,dot);icon(group,i);const label=S('text',{y:48,'text-anchor':'middle',fill:'#e6f7ff','font-size':14,'font-weight':'600'});label.textContent=name;group.append(label);svg.append(group);const open=()=>{window.TOSMission.show('library');const sel=document.getElementById('source');if([...sel.options].some(o=>o.value===name)){sel.value=name;document.getElementById('search').value='';document.getElementById('category').value='';sel.dispatchEvent(new Event('input'))}};group.onclick=open;group.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();open()}};nodes.push({name,kind,interval,line,dot,open})});
svg.append(S('circle',{cx:500,cy:240,r:113,fill:'url(#coreGlow)'}),S('circle',{cx:500,cy:240,r:71,fill:'#102f49',stroke:'#76eeff','stroke-width':2,filter:'url(#glow)'}));
for(const r of [48,69])svg.append(S('ellipse',{cx:500,cy:240,rx:r,ry:r*.5,fill:'none',stroke:'#66d8f1',opacity:.42,transform:'rotate(-25 500 240)'}));
for(let i=0;i<3;i++)svg.append(S('rect',{x:480,y:264+i*9,width:40,height:6,rx:2,fill:'#61daf4',opacity:.8}));
const hub=S('text',{x:500,y:230,'text-anchor':'middle',fill:'#f0fdff','font-size':30,'font-weight':'bold'});hub.textContent='TOS';const sub=S('text',{x:500,y:250,'text-anchor':'middle',fill:'#b8dbe8','font-size':13,'letter-spacing':2});sub.textContent='DATA CENTRE';svg.append(hub,sub);
const stats=E('div',null,'network-stats'),pub=E('p','Awaiting collector publication','muted'),motion=E('button','Pause animation');motion.type='button';motion.onclick=()=>{const p=root.classList.toggle('network-paused');motion.textContent=p?'Resume animation':'Pause animation'};
const hero=E('div',null,'v6-hero'),visual=E('div',null,'v6-visual'),side=E('aside',null,'v6-status'),summary=E('div',null,'v6-metrics'),feed=E('div',null,'v6-feed');side.append(E('h3','Network & system status'),summary,E('h3','Recently collected records'),feed);visual.append(svg,motion,pub);hero.append(visual,side);root.append(hero,stats);
const library=E('details');library.append(E('summary','International research archive directory ('+archives.length+' resources)'),E('p','These are official research portals, not additional continuously synchronized feeds. Access rules and proprietary periods apply.','muted'));const cards=E('div',null,'network-stats');for(const [name,desc,url] of archives){const a=E('a',name);a.href=url;a.target='_blank';a.rel='noopener noreferrer';const card=E('article',null,'network-source');card.append(a,E('small',desc));cards.append(card)}library.append(cards);root.append(library);
let latest=null,failed=false;
function render(){const d=latest||{};stats.replaceChildren();summary.replaceChildren();feed.replaceChildren();const ss=Object.values(d.status||{});for(const [label,value] of [['Sources healthy',ss.filter(s=>s.ok).length+' / '+sources.length],['Collected records',d.records?.length?.toLocaleString()??'—'],['Source errors',ss.filter(s=>!s.ok).length],['Pending alerts',d.notification?.pending??'—']]){const card=E('div',null,'v6-metric');card.append(E('small',label),E('strong',String(value)));summary.append(card)}for(const r of [...(d.records||[])].sort((a,b)=>String(b.collected_at||'').localeCompare(String(a.collected_at||''))).slice(0,5)){const btn=E('button',null,'v6-feed-row');btn.append(E('small',r.source+' · '+(r.collected_at?new Date(r.collected_at).toLocaleString():'time unavailable')),E('strong',r.title));btn.onclick=()=>{window.TOSMission.show('research');window.TOSResearch.open(r,d.records)};feed.append(btn)}pub.textContent=(failed?'Latest refresh failed; cached status only. ':'')+(d.generated_at?'Cloud publication: '+new Date(d.generated_at).toLocaleString():'Awaiting collector publication');
 for(const n of nodes){const s=d.status?.[n.name],t=Date.parse(s?.checked||''),age=Number.isFinite(t)?(Date.now()-t)/60000:null;const fresh=!failed&&s?.ok===true&&age!==null&&age>=-5&&age<=n.interval+30;const label=!s?'Awaiting first check':s.ok!==true?'Last check failed':fresh?'Recent successful check':'Last successful check (stale)';n.dot.setAttribute('stroke',fresh?'#67f5df':s&&!s.ok?'#ef7979':'#8194a8');n.line.setAttribute('stroke',fresh?'#60e2df':s&&!s.ok?'#c77b7b':'#53667a');n.line.classList.toggle('network-flow',fresh);n.line.setAttribute('filter',fresh?'url(#glow)':'none');const card=E('article',null,'network-source');card.append(E('strong',n.name),E('small',n.kind),E('span',label,fresh?'ok':s&&!s.ok?'err':'muted'),E('small',s?.checked?new Date(s.checked).toLocaleString():'No published check'),E('small',s?.ok?String(s.rows??'—')+' records in last check':'—'));const b=E('button','View collected records');b.type='button';b.onclick=()=>{window.TOSMission.show('library');const sel=document.getElementById('source');if([...sel.options].some(o=>o.value===n.name)){sel.value=n.name;document.getElementById('search').value='';document.getElementById('category').value='';sel.dispatchEvent(new Event('input'))}};b.disabled=!s;card.append(b);stats.append(card)}
}
window.TOSNetwork={update:d=>{latest=d;failed=false;render()},fail:()=>{failed=true;render()}};render();setInterval(render,60000);
})();