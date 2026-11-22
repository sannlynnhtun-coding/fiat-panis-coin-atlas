import requests, json, re, hashlib, time
from bs4 import BeautifulSoup
from pathlib import Path
from urllib.parse import urljoin, urlparse, unquote
from concurrent.futures import ThreadPoolExecutor
BASE='https://www.fiat-panis.de/'
errors=[]
import threading
local=threading.local()
def fetch(url):
    for attempt in range(3):
        try:
            
            if not hasattr(local,'session'): local.session=requests.Session()
            r=local.session.get(url,timeout=40); r.raise_for_status(); return r
        except Exception as e:
            if attempt==2: errors.append({'url':url,'error':str(e)}); return None
            time.sleep(1)
def page(url):
    name=unquote(urlparse(url).path).lstrip('/') or 'index.html'
    target=Path('archive')/name
    if target.exists(): raw=target.read_bytes()
    else:
        r=fetch(url)
        if r is None:return None
        raw=r.content; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(raw)
    return BeautifulSoup(raw.decode('iso-8859-1'),'html.parser')
def clean(el):return el.get_text(' ',strip=True) if el else ''
home=page(BASE)
countries=[]
for tr in home.select('tr'):
    a=next((a for a in tr.find_all('a',href=re.compile(r'\.html')) if clean(a)),None)
    if a is None: a=tr.find('a',href=re.compile(r'\.html'))
    if a and not clean(a) and a.find('img'): a.append(a.find('img').get('alt',''))
    if a and clean(a) and '_coin' not in a['href']:
        cells=tr.find_all('td',recursive=False)
        nums=[clean(t) for t in cells if clean(t).isdigit()]
        countries.append({'name':clean(a),'url':urljoin(BASE,a['href']),'known':int(nums[0]) if nums else 0})
print('Countries',len(countries),flush=True)
def country(c):
    soup=page(c['url'])
    if not soup:return []
    links={urljoin(c['url'],a['href']).split('#')[0] for a in soup.select('a[href]') if '_coin' in a['href'].lower()}
    links.add(c['url'])
    result=[]
    for url in sorted(links):
        detail=page(url)
        if not detail:continue
        for h in detail.find_all('h3'):
            table=h.find_next_sibling('table')
            if table is None or not table.find(string=re.compile('Bezeichnung')):continue
            title=clean(h); anchor=h.find('a',attrs={'name':True}) or h.find_previous('a',attrs={'name':True})
            fields={}
            for row in table.select(':scope > tbody > tr'):
                cells=row.find_all('td',recursive=False)
                if len(cells)>1 and clean(cells[0]):fields[clean(cells[0])]=clean(cells[1])
            images=[{'url':urljoin(url,i['src']),'alt':i.get('alt',title)} for i in table.select('img[src]') if 'Bilder/' in i['src'] and not re.search(r'haken|suche|favicon',i['src'])]
            years=re.findall(r'\b(?:18|19|20)\d{2}\b',title)
            tech=next((v for k,v in fields.items() if 'techn' in k.lower()),'')
            material=re.search(r'Material:\s*([^;]+)',tech)
            desc=[clean(td) for td in table.select('td[colspan="2"]') if clean(td).startswith(('Motivseite:','Wertseite:'))]
            result.append({'id':hashlib.sha1((url+title+(anchor['name'] if anchor else '')).encode()).hexdigest()[:12],'country':c['name'],'title':title,'years':[int(y) for y in years],'year':int(years[-1]) if years else None,'material':material.group(1).strip().rstrip('.') if material else 'Unspecified','technical':tech,'notes':fields.get('Anmerkung',''),'occasion':fields.get('Ausgabeanlass',''),'catalogue':fields.get('Katalognummern',''),'description':desc,'images':images,'source':url+('#'+anchor['name'] if anchor else '')})
    print(c['name'],len(result),flush=True);return result
with ThreadPoolExecutor(max_workers=10) as pool: coins=[x for group in pool.map(country,countries) for x in group]
Path('public/data/catalogue.json').write_text(json.dumps({'source':BASE,'retrieved':'2026-11-22','countries':countries,'coins':coins,'errors':errors},ensure_ascii=False),encoding='utf-8')
urls=sorted({i['url'] for c in coins for i in c['images']})
def download(url):
    name=hashlib.sha1(url.encode()).hexdigest()[:16]+Path(urlparse(url).path).suffix.lower()
    target=Path('public/images')/name
    if not target.exists():
        r=fetch(url)
        if r is None:return url,None
        target.write_bytes(r.content)
    return url,'/images/'+name
print('Downloading',len(urls),'images',flush=True)
with ThreadPoolExecutor(max_workers=10) as pool: assets=dict(pool.map(download,urls))
for c in coins:
    for i in c['images']:i['local']=assets.get(i['url'])
data={'source':BASE,'retrieved':'2026-11-22','countries':countries,'coins':coins,'errors':errors}
Path('public/data/catalogue.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
Path('archive/import-report.json').write_text(json.dumps({'countries':len(countries),'coins':len(coins),'images':len(urls),'errors':errors},ensure_ascii=False,indent=2),encoding='utf-8')
print('DONE',len(coins),'coins;',len(errors),'errors',flush=True)


