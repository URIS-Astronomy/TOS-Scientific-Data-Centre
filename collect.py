"""TOS cloud collector; public scientific metadata, not discovery claims."""
import datetime as dt, json, os, pathlib, re, urllib.request, urllib.parse, html
ROOT=pathlib.Path(__file__).parent
NOW=dt.datetime.now(dt.timezone.utc)
STAMP=NOW.isoformat()
STATE=ROOT/'state.json'
SITE=ROOT/'site'
def http(url,data=None,headers=None):
    req=urllib.request.Request(url,data=data,headers={'User-Agent':'TOS Scientific Data Centre/1.0',**(headers or {})})
    with urllib.request.urlopen(req,timeout=40) as r:
        b=r.read(16000001)
        if len(b)>16000000: raise ValueError('Response exceeds limit')
        return b
def query(base,**params): return base+'?'+urllib.parse.urlencode(params)
def js(url,data=None): return json.loads(http(url,data))
def classify(text):
    patterns=[(r'\bGRB\b|GRB\d|gamma.ray burst','GRB'),(r'neutrino|IceCube','Neutrinos'),(r'gravitational wave|kilonova|\bLVK\b','Gravitational waves'),(r'supernova|\bSN\s*20\d\d','Supernovae'),(r'protostar|young stellar|\bYSO\b','Protostars'),(r'nebula','Nebulae'),(r'galax(y|ies)|\bAGN\b','Galaxies'),(r'black hole','Black holes'),(r'comet|\b[123]I/','Comets'),(r'asteroid','Asteroids'),(r'exoplanet','Exoplanets'),(r'\b(Jupiter|Saturn|Mars|Neptune|Uranus|Venus|Mercury)\b','Planets'),(r'\b(moon|Titan|Europa)\b','Moons'),(r'\bstar\b|stellar','Stars')]
    return next((c for p,c in patterns if re.search(p,text,re.I)),None)
def record(source,key,title,category,kind,url,data):
    return dict(id=source+':'+str(key),source=source,title=str(title),category=category,kind=kind,url=url,collected_at=STAMP,data=data)
def parse_gcn(body):
    from html.parser import HTMLParser
    class Links(HTMLParser):
        def __init__(self):
            super().__init__(convert_charrefs=True)
            self.key=None
            self.parts=[]
            self.rows={}
        def handle_starttag(self,tag,attrs):
            if tag!='a': return
            href=dict(attrs).get('href') or ''
            path=urllib.parse.urlsplit(href).path
            m=re.fullmatch(r'(?:/?circulars/)?(\d+)/?',path)
            if not m: return
            self.key=m.group(1)
            self.parts=[]
        def handle_data(self,data):
            if self.key: self.parts.append(data)
        def handle_endtag(self,tag):
            if tag!='a' or not self.key: return
            key=self.key
            title=' '.join(''.join(self.parts).split())
            self.key=None
            if not title or re.fullmatch(r'(?:GCN\s+)?(?:Circular\s+)?#?\d+',title,re.I): return
            x=record('GCN',key,title,classify(title) or 'Transients','Scientific circular','https://gcn.nasa.gov/circulars/'+key,{'circular_id':key,'subject':title})
            self.rows[x['id']]=x
    p=Links()
    p.feed(body)
    if not p.rows: raise ValueError('GCN index not recognized')
    return list(p.rows.values())
def gcn():
    return parse_gcn(http('https://gcn.nasa.gov/circulars/',headers={'Accept':'text/html','User-Agent':'Mozilla/5.0 (compatible; TOS Scientific Data Centre/1.1)'}).decode())
def mast(mission):
    mjd=NOW.timestamp()/86400+40587
    out=[]
    for page in range(1,6):
        req={'service':'Mast.Caom.Filtered','params':{'columns':'*','filters':[{'paramName':'obs_collection','values':[mission]},{'paramName':'dataRights','values':['public']},{'paramName':'t_obs_release','values':[{'min':mjd-3,'max':mjd}]}]},'format':'json','pagesize':200,'page':page}
        r=js('https://mast.stsci.edu/api/v0/invoke',urllib.parse.urlencode({'request':json.dumps(req)}).encode())
        if r.get('status') not in (None,'COMPLETE') or not isinstance(r.get('data'),list): raise ValueError('MAST incomplete')
        for x in r['data']:
            if str(x.get('dataRights','')).lower()!='public' or x.get('obsid') is None: continue
            target=x.get('target_name') or 'Unknown target'
            out.append(record(mission,x['obsid'],mission+' public release: '+str(target),classify(str(target)+' '+str(x.get('target_classification',''))) or 'Archive releases','Public observation metadata','https://mast.stsci.edu/portal/Mashup/Clients/Mast/Portal.html',x))
        if len(r['data'])<200: return out
    raise ValueError('MAST exceeds 1000 rows; incomplete window')
def exo():
    q='select top 200 pl_name,hostname,disc_year,discoverymethod,rowupdate,pl_orbper,pl_rade,sy_dist from ps where default_flag=1 order by rowupdate desc,pl_name'
    return [record('Exoplanet Archive',x['pl_name']+'|'+str(x.get('rowupdate')),x['pl_name']+' catalogue update','Exoplanets','Catalogue update','https://exoplanetarchive.ipac.caltech.edu/',x) for x in js(query('https://exoplanetarchive.ipac.caltech.edu/TAP/sync',query=q,format='json'))]
def cad():
    r=js(query('https://ssd-api.jpl.nasa.gov/cad.api',**{'date-min':NOW.date().isoformat(),'date-max':(NOW.date()+dt.timedelta(days=30)).isoformat(),'dist-max':'0.05','fullname':'true'}))
    if str(r.get('count'))=='0': return []
    if not isinstance(r.get('data'),list): raise ValueError('JPL invalid response')
    out=[]
    for row in r['data']:
        x=dict(zip(r['fields'],row))
        title=str(x.get('fullname') or x['des']).strip()
        out.append(record('JPL CAD',str(x['des'])+'|'+str(x['cd']),title+' predicted Earth approach',classify(title) or 'Small bodies','Predicted approach, not discovery','https://ssd.jpl.nasa.gov/tools/sbdb_lookup.html#/?sstr='+urllib.parse.quote(str(x['des'])),x))
    return out
def parse_solar(rows):
    if not isinstance(rows,list): raise ValueError('NOAA response not a list')
    out=[]
    for x in rows:
        if not isinstance(x,dict): raise ValueError('Invalid NOAA row')
        start=x.get('begin_time')
        peak=x.get('max_class')
        if not start or not peak or not re.fullmatch(r'[ABCMX]\d+(?:\.\d+)?',str(peak)): continue
        out.append(record('NOAA GOES',str(start)+'|'+str(peak),'GOES solar flare '+str(peak),'Solar flares','Operational X-ray flare report','https://www.swpc.noaa.gov/products/goes-x-ray-flux',x))
    if rows and not out: raise ValueError('No recognized flare rows')
    return out
def solar():
    return parse_solar(js('https://services.swpc.noaa.gov/json/goes/primary/xray-flares-7-day.json'))
def parse_gw(payload):
    events=payload.get('events') if isinstance(payload,dict) else None
    if not isinstance(events,dict): raise ValueError('GWOSC event dictionary missing')
    out=[]
    for key,x in events.items():
        if not isinstance(x,dict): continue
        name=x.get('commonName') or key
        if not re.fullmatch(r'GW[0-9A-Za-z_+-]+',str(name)): continue
        # Preserve catalogue version, not a new detection announcement.
        out.append(record('GWOSC',key,str(name)+' public event catalogue','Gravitational waves','Published catalogue entry','https://gwosc.org/eventapi/',x))
    if events and not out: raise ValueError('No recognized GW events')
    return out
def gw():
    return parse_gw(js('https://gwosc.org/eventapi/jsonfull/GWTC/'))
SOURCES={'GCN':(15,gcn),'JWST':(60,lambda:mast('JWST')),'HST':(60,lambda:mast('HST')),'Exoplanet Archive':(360,exo),'JPL CAD':(360,cad),'NOAA GOES':(30,solar),'GWOSC':(360,gw)}
def update(s,source,rows):
    seen=s.setdefault('seen',{}).setdefault(source,{})
    initial=source not in s.setdefault('initialized',[])
    for x in rows:
        if x['id'] not in seen:
            seen[x['id']]=STAMP
            s.setdefault('records',{})[x['id']]=x
            if not initial:
                s.setdefault('pending',{})[x['id']]=x
                journal=s.setdefault('alert_history',{})
                journal[x['id']]={k:x[k] for k in ('id','source','title','category','kind','url','collected_at')}
                journal[x['id']]['type']='new_record'
    if initial: s['initialized'].append(source)
    s.setdefault('status',{})[source]={'ok':True,'checked':STAMP,'rows':len(rows),'baseline':initial}
    return initial
def push(topic,title,message,link):
    if not re.fullmatch(r'[A-Za-z0-9_-]{24,64}',topic): raise ValueError('Invalid topic')
    payload=json.dumps({'topic':topic,'title':title,'message':message,'click':link,'tags':['telescope']}).encode()
    http('https://ntfy.sh/',payload,{'Content-Type':'application/json'})

def enrich_reports(s):
    """Fetch official individual GCN JSON; keep bounded retries independent of source polling."""
    from concurrent.futures import ThreadPoolExecutor
    records=s.get('records',{})
    candidates=[r for r in records.values() if r['source']=='GCN' and not r.get('data',{}).get('body') and re.fullmatch(r'GCN:\d+',r['id'])]
    candidates.sort(key=lambda r:int(r['id'].split(':')[1]),reverse=True)
    def get(r):
        key=r['id'].split(':')[1]
        try:
            j=js('https://gcn.nasa.gov/circulars/'+key+'.json')
            if str(j.get('circularId'))!=key or not isinstance(j.get('body'),str) or not j['body'].strip(): raise ValueError('Invalid circular')
            if len(j['body'])>200000: raise ValueError('Report too large')
            return r['id'],{k:j[k] for k in ('body','subject','eventId','eventType','createdOn','circularId','format') if k in j}
        except Exception as e:
            print('GCN report',key,'unavailable',type(e).__name__)
            return r['id'],None
    with ThreadPoolExecutor(max_workers=4) as pool:
        for key,details in pool.map(get,candidates[:24]):
            if details:
                records[key]['data'].update(details)
                if key in s.get('pending',{}): s['pending'][key]['data'].update(details)
    gcn_records=[r for r in records.values() if r['source']=='GCN']
    s['report_status']={'checked':STAMP,'available':sum(bool(r['data'].get('body')) for r in gcn_records),'total':len(gcn_records)}


def enrich_products(s):
    """Cache bounded public MAST product indexes, not binary files."""
    from concurrent.futures import ThreadPoolExecutor
    records=s.get('records',{})
    candidates=[r for r in records.values() if r['source'] in ('JWST','HST') and str(r['data'].get('intentType','')).lower()!='calibration' and not isinstance(r['data'].get('tos_products'),list) and re.fullmatch(r'\d+',str(r['data'].get('obsid','')))]
    candidates.sort(key=lambda r:(r['collected_at'],r['id']),reverse=True)
    def get(r):
        try:
            req={'service':'Mast.Caom.Products','params':{'obsid':str(r['data']['obsid'])},'format':'json','pagesize':1000,'page':1}
            j=js('https://mast.stsci.edu/api/v0/invoke',urllib.parse.urlencode({'request':json.dumps(req)}).encode())
            if j.get('status')!='COMPLETE' or not isinstance(j.get('data'),list): raise ValueError('Invalid product response')
            rows=[]
            for x in j['data']:
                if not re.fullmatch(r'mast:[A-Za-z0-9_-]+/product/[A-Za-z0-9_.+\-]+',str(x.get('dataURI',''))): continue
                if str(x.get('dataRights','')).upper() in ('EXCLUSIVE','PROPRIETARY'): continue
                rows.append({k:x.get(k) for k in ('dataURI','productFilename','productType','productSubGroupDescription','calib_level','size')})
            rows.sort(key=lambda x: (str(x.get('productType')).upper()!='SCIENCE',not str(x.get('productFilename')).lower().endswith('.fits')))
            return r['id'],rows[:80],len(rows)
        except Exception as e:
            print('MAST product index unavailable',r['id'],type(e).__name__)
            return r['id'],None,0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for key,rows,count in pool.map(get,candidates[:12]):
            if rows is not None:
                records[key]['data']['tos_products']=rows
                records[key]['data']['tos_product_count']=count
    eligible=[r for r in records.values() if r['source'] in ('JWST','HST') and str(r['data'].get('intentType','')).lower()!='calibration']
    s['product_status']={'checked':STAMP,'cached':sum(isinstance(r['data'].get('tos_products'),list) for r in eligible),'total':len(eligible)}

def main():
    s=json.loads(STATE.read_text()) if STATE.exists() else {}
    for name,(interval,fn) in SOURCES.items():
        last=s.get('status',{}).get(name,{}).get('checked')
        if last and s.get('status',{}).get(name,{}).get('ok') and (NOW-dt.datetime.fromisoformat(last)).total_seconds()<interval*60-60: continue
        try: update(s,name,fn())
        except Exception as e:
            s.setdefault('status',{})[name]={'ok':False,'checked':STAMP,'error':type(e).__name__}
            print(name,'FAILED',type(e).__name__,str(e)[:250])
    enrich_reports(s)
    enrich_products(s)
    pending=s.setdefault('pending',{})
    topic=os.environ.get('NTFY_TOPIC','')
    try:
        if not topic: raise ValueError('NTFY_TOPIC not configured')
        link='https://uris-astronomy.github.io/TOS-Scientific-Data-Centre/#alerts'
        if os.environ.get('TEST_PUSH')=='true' or not s.get('push_test_accepted'):
            push(topic,'TOS TEST','Cloud notification test only; not a scientific event.',link)
            s['push_test_accepted']=STAMP
        if pending:
            rows=list(pending.values())
            msg='\n'.join(x['source']+': '+x['title'] for x in rows[:6])
            push(topic,'TOS: '+str(len(rows))+' new records',msg[:1500],link)
            pending.clear()
        s['notification']={'ok':True,'checked':STAMP,'pending':len(pending),'test_accepted_at':s.get('push_test_accepted')}
    except Exception as e:
        s['notification']={'ok':False,'checked':STAMP,'pending':len(pending),'error':type(e).__name__ if topic else 'NTFY_TOPIC not configured'}
    history=sorted(s.get('alert_history',{}).values(),key=lambda x:(x['collected_at'],x['id']),reverse=True)[:2000]
    s['alert_history']={x['id']:x for x in history}
    records=sorted(s.get('records',{}).values(),key=lambda x:x['collected_at'],reverse=True)[:5000]
    s['records']={x['id']:x for x in records}
    SITE.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(s,ensure_ascii=False,separators=(',',':')))
    (SITE/'data.json').write_text(json.dumps({'generated_at':STAMP,'records':records,'status':s.get('status',{}),'notification':s['notification'],'alerts':history,'report_status':s.get('report_status',{}),'product_status':s.get('product_status',{})},ensure_ascii=False,separators=(',',':')))
if __name__=='__main__': main()
