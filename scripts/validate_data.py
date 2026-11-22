from pathlib import Path
from urllib.parse import urlparse,unquote
import json,imghdr
root=Path(__file__).resolve().parents[1]
d=json.loads((root/'public/data/catalogue.json').read_text(encoding='utf8'))
assert len({c['id'] for c in d['coins']})==len(d['coins']),'Duplicate coin IDs'
missing=[]
for c in d['coins']:
 assert c['source'].startswith('https://www.fiat-panis.de/')
 assert (root/'archive'/unquote(urlparse(c['source']).path).lstrip('/')).exists(),c['source']
 for i in c['images']:
  if i.get('local'):assert (root/'public'/i['local'].lstrip('/')).exists(),i['local']
  else:missing.append(i['url'])
files=list((root/'public/images').glob('*'))
assert all(imghdr.what(p) for p in files),'Invalid image files'
assert d['sourceKnownCount']==913,d['sourceKnownCount']
assert len(d['countries'])==121,len(d['countries'])
print(f"PASS: {len(d['coins'])} unique records, {len(files)} valid local images, {len(missing)} unavailable image references, all source pages archived")
print('Download errors:',len(d['errors']))
