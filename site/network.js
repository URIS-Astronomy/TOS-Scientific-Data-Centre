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
const svg=S('svg',{viewBox:'0 0 720 400',role:'img','aria-label':'Archive collection network simulation'});svg.classList.add('network-svg');
const center=[360,200],orbits=S('g');for(const r of [65,110,165])orbits.append(S('ellipse',{cx:360,cy:200,rx:r*1.4,ry:r,fill:'none',stroke:'#315a73','stroke-dasharray':'4 8'}));svg.append(orbits);
const nodes=[];
sources.forEach(([name,kind,interval],i)=>{const angle=-Math.PI/2+i*2*Math.PI/sources.length,x=360+245*Math.cos(angle),y=200+148*Math.sin(angle);const line=S('line',{x1:x,y1:y,x2:center[0],y2:center[1],stroke:'#52697f','stroke-width':2});const group=S('g');const dot=S('circle',{cx:x,cy:y,r:17,fill:'#263b4f',stroke:'#7794a5','stroke-width':2});const label=S('text',{x,y:y+31,'text-anchor':'middle',fill:'#c0d7eb','font-size':13});label.textContent=name;group.append(dot,label);svg.append(line,group);nodes.push({name,kind,interval,line,dot})});
svg.append(S('circle',{cx:360,cy:200,r:49,fill:'#123b52',stroke:'#79e5ed','stroke-width':2}));const hub=S('text',{x:360,y:195,'text-anchor':'middle',fill:'#dffcff','font-size':19,'font-weight':'bold'});hub.textContent='TOS';const sub=S('text',{x:360,y:214,'text-anchor':'middle',fill:'#b8dbe8','font-size':10});sub.textContent='DATA CENTRE';svg.append(hub,sub);
const stats=E('div',null,'network-stats'),pub=E('p','Awaiting collector publication','muted'),motion=E('button','Pause animation');motion.type='button';motion.onclick=()=>{const p=root.classList.toggle('network-paused');motion.textContent=p?'Resume animation':'Pause animation'};root.append(svg,motion,pub,stats);
const library=E('details');library.append(E('summary','International research archive directory ('+archives.length+' resources)'),E('p','These are official research portals, not additional continuously synchronized feeds. Access rules and proprietary periods apply.','muted'));const cards=E('div',null,'network-stats');for(const [name,desc,url] of archives){const a=E('a',name);a.href=url;a.target='_blank';a.rel='noopener noreferrer';const card=E('article',null,'network-source');card.append(a,E('small',desc));cards.append(card)}library.append(cards);root.append(library);
let latest=null,failed=false;
function render(){const d=latest||{};stats.replaceChildren();pub.textContent=(failed?'Latest refresh failed; cached status only. ':'')+(d.generated_at?'Cloud publication: '+new Date(d.generated_at).toLocaleString():'Awaiting collector publication');
 for(const n of nodes){const s=d.status?.[n.name],t=Date.parse(s?.checked||''),age=Number.isFinite(t)?(Date.now()-t)/60000:null;const fresh=!failed&&s?.ok===true&&age!==null&&age>=-5&&age<=n.interval+30;const label=!s?'Awaiting first check':s.ok!==true?'Last check failed':fresh?'Recent successful check':'Last successful check (stale)';n.dot.setAttribute('fill',fresh?'#177e7b':s&&!s.ok?'#9b4444':'#53667a');n.line.setAttribute('stroke',fresh?'#60e2df':s&&!s.ok?'#c77b7b':'#53667a');n.line.classList.toggle('network-flow',fresh);const card=E('article',null,'network-source');card.append(E('strong',n.name),E('small',n.kind),E('span',label,fresh?'ok':s&&!s.ok?'err':'muted'),E('small',s?.checked?new Date(s.checked).toLocaleString():'No published check'),E('small',s?.ok?String(s.rows??'—')+' records in last check':'—'));const b=E('button','View collected records');b.type='button';b.onclick=()=>{window.TOSMission.show('library');const sel=document.getElementById('source');if([...sel.options].some(o=>o.value===n.name)){sel.value=n.name;document.getElementById('search').value='';document.getElementById('category').value='';sel.dispatchEvent(new Event('input'))}};b.disabled=!s;card.append(b);stats.append(card)}
}
window.TOSNetwork={update:d=>{latest=d;failed=false;render()},fail:()=>{failed=true;render()}};render();setInterval(render,60000);
})();