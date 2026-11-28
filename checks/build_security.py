"""Generate restrictive HTML CSP for GitHub Pages (no server headers available).
Hash trusted inline scripts, reject inline event handlers and block foreign scripts.
"""
from pathlib import Path
import re,hashlib,base64
p=Path(__file__).resolve().parents[1]/'site'/'index.html'
s=p.read_text()
s=re.sub(r'<meta http-equiv="Content-Security-Policy" content="[^"]*">\n?', '', s)
assert not re.search(r'<[^>]+\son[a-z]+\s*=',s,re.I),'Inline event handlers must use addEventListener'
scripts=re.findall(r'<script(?:\s[^>]*)?>(.*?)</script>',s,re.S|re.I)
hashes=['sha256-'+base64.b64encode(hashlib.sha256(x.encode()).digest()).decode() for x in scripts if x.strip()]
policy="; ".join(["default-src 'self'","script-src 'self' "+" ".join("'"+x+"'" for x in hashes),"script-src-attr 'none'","style-src 'self' 'unsafe-inline'","img-src 'self' data: blob: https:","connect-src 'self' https://mast.stsci.edu https://api.open-meteo.com https://geocoding-api.open-meteo.com https://gibs.earthdata.nasa.gov https://cdn.jsdelivr.net","worker-src 'self' blob:","font-src 'self' data:","object-src 'none'","base-uri 'none'","form-action 'none'","frame-src 'none'"])
assert '<meta charset="utf-8">' in s
s=s.replace('<meta charset="utf-8">','<meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="'+policy+'">\n',1)
p.write_text(s)
print('CSP generated with',len(hashes),'trusted inline script hashes')
