"""Retain index-only records and countries without published detail pages."""
from pathlib import Path
from bs4 import BeautifulSoup
from urllib.parse import urljoin,urlparse,unquote
import json,hashlib,re
p=Path('public/data/catalogue.json'); d=json.loads(p.read_text(encoding='utf8'))
def clean(e):return e.get_text(' ',strip=True)
d['countries']=[c for c in d['countries'] if c['name']!='Summe']
by_source={c['source']:c for c in d['coins']}
for country in d['countries']:
 if not country['url']:continue
 file=Path('archive')/unquote(urlparse(country['url']).path).lstrip('/')
 if not file.exists():continue
 soup=BeautifulSoup(file.read_bytes().decode('latin1'),'html.parser')
 for a in soup.select('a[href]'):
  if '_coin' not in a['href'].lower() or '#' not in a['href'] or not clean(a):continue
  source=urljoin(country['url'],a['href'])
  if source in by_source:continue
  title=clean(a)
  if not re.search(r'\d',title) and a.parent.name=='td': title=next(a.parent.stripped_strings,'')+' · '+title
  years=[int(y) for y in re.findall(r'\b(?:18|19|20)\d{2}\b',title)]
  c={'id':hashlib.sha1((source+title).encode()).hexdigest()[:12],'country':country['name'],'title':title,'years':years,'year':years[-1] if years else None,'material':'Unspecified','technical':'','occasion':'','catalogue':'','description':[],'notes':'Index-only entry: the source lists this coin but no detailed record was found.','images':[],'source':source,'summaryOnly':True}
  d['coins'].append(c);by_source[source]=c
home=BeautifulSoup(Path('archive/index.html').read_bytes().decode('latin1'),'html.parser')
for tr in home.select('tr'):
 cells=tr.find_all('td',recursive=False)
 if len(cells)<4:continue
 name=clean(cells[1]); nums=[clean(t) for t in cells[2:4]]
 if name=='Summe' or not nums[0].isdigit() or not name or any(c['name']==name for c in d['countries']):continue
 d['countries'].append({'name':name,'url':None,'known':int(nums[0]),'summaryOnly':True})
for c in d['coins']:
 c['id']=hashlib.sha1((c['source']+c['title']).encode()).hexdigest()[:12]
 c['years']=[int(y) for y in re.findall(r'\b(?:18|19|20)\d{2}\b',c['title'])]
d['sourceKnownCount']=sum(c['known'] for c in d['countries'])
p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
report={'countries':len(d['countries']),'linkedCountries':sum(bool(c['url']) for c in d['countries']),'detailedRecords':sum(not c.get('summaryOnly') for c in d['coins']),'indexOnlyRecords':sum(bool(c.get('summaryOnly')) for c in d['coins']),'totalRecords':len(d['coins']),'localImages':len(list(Path('public/images').glob('*'))),'errors':d['errors']}
Path('archive/import-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=True))

