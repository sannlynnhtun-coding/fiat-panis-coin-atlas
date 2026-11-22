"""Create a cached English edition; retain all source fields and stable record IDs."""
import concurrent.futures, datetime, hashlib, json, re, threading, time
from pathlib import Path
import requests
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'public/data/catalogue.json'
CACHE=ROOT/'archive/english-translations-v2.json'
COUNTRIES={
'Adschman':'Ajman','Ägypten':'Egypt','Äthiopien':'Ethiopia','Algerien':'Algeria','Arabische Emirate':'United Arab Emirates','Bolivien':'Bolivia','Botsuana':'Botswana','Brasilien':'Brazil','Bulgarien':'Bulgaria','Cook-Inseln':'Cook Islands','Deutschland':'Germany','Dominikanische Rep.':'Dominican Republic','Fidschi':'Fiji','Indien':'India','Indonesien':'Indonesia','Irak':'Iraq','Island':'Iceland','Italien':'Italy','Jamaika':'Jamaica','Jemen':'Yemen','Jordanien':'Jordan','Kambodscha':'Cambodia','Kap Verde':'Cape Verde','Komoren':'Comoros','Kongo':'Congo','Korea (Nord)':'North Korea','Korea (Süd)':'South Korea','Kroatien':'Croatia','Kuba':'Cuba','Libanon':'Lebanon','Madagaskar':'Madagascar','Malediven':'Maldives','Malteserorden':'Order of Malta','Man':'Isle of Man','Marokko':'Morocco','Mazedonien':'North Macedonia','Mosambik':'Mozambique','Ostkaribische Staaten':'East Caribbean States','Philippinen':'Philippines','Polen':'Poland','Ruanda':'Rwanda','Rumänien':'Romania','Salomonen':'Solomon Islands','Sambia':'Zambia','São Tomé & Príncipe':'São Tomé and Príncipe','Saudi Arabien':'Saudi Arabia','Schweden':'Sweden','Serbien':'Serbia','Seschellen':'Seychelles','Singapur':'Singapore','Slowenien':'Slovenia','Spanien':'Spain','Südafrika':'South Africa','Swasiland':'Eswatini (Swaziland)','Syrien':'Syria','Tansania':'Tanzania','Trinidad & Tobago':'Trinidad and Tobago','Türkei':'Turkey','Tunesien':'Tunisia','Marianen Inseln':'Mariana Islands','Ungarn':'Hungary','Vatikan':'Vatican City','Westafrika':'West Africa','Zypern':'Cyprus'}
# Publication names and currency names remain source identifiers.
TERMS={
'Motivseite':'Design side','Wertseite':'Value side','Umschrift':'surrounding inscription','Jahreszahl':'year','Wertangabe':'denomination','Wertziffer':'value numeral','Wertzahl':'value numeral','Münzstättenzeichen':'mint mark','Münzzeichen':'mint mark','Prägerichtung':'die alignment','kopfwendig':'opposed dies','gleichständig':'aligned dies','seitenwendig':'aligned dies','rund':'round','Gewicht':'Weight','Material':'Material','Rand':'Edge','Auflage':'Mintage','Durchmesser':'Diameter','Stück':'pieces','geriffelt':'reeded','glatt':'plain','Sicherheitsrand':'security edge','sechseckig':'hexagonal','siebeneckig':'heptagonal','achteckig':'octagonal','zwölfeckig':'dodecagonal','Silber':'silver','Gold':'gold','Kupfer':'copper','Nickel':'nickel','Messing':'brass','Messsing':'brass','Bronze':'bronze','Eisen':'iron','Stahl':'steel','Aluminium':'aluminium','galvanisiert':'electroplated','plattiert':'clad','Ring':'ring','Pille':'centre','Probe':'pattern','Polierte Platte':'proof','Normalprägung':'standard strike','G. Schön Weltmünzkatalog':'G. Schön World Coin Catalogue'}
def glossary(text):
    for de,en in sorted(TERMS.items(),key=lambda item:-len(item[0])):
        text=re.sub(r'(?<!\w)'+re.escape(de)+r'(?!\w)',lambda _:en,text)
    # Alloy abbreviations used by the source; longest match first.
    for de,en in [('Al-N-Bronze','aluminium-nickel bronze'),('Al-N-Bro','aluminium-nickel bronze'),('Al-N-Bro-Pille','aluminium-nickel bronze centre'),('Al-Bro','aluminium bronze'),('K-N-Zk','copper-nickel-zinc'),('K-N','copper-nickel'),('K.N','copper-nickel'),('N-Me','nickel brass')]:
        text=re.sub(r'(?<!\w)'+re.escape(de)+r'(?!\w)',lambda _:en,text)
    text=re.sub(r'\b(\d+(?:[,.]\d+)?)er\s+(silver|gold)',r'\1‰ \2',text)
    return text

def material(text):
    text=glossary(text)
    for de,en in [('K','copper'),('N','nickel'),('Me','brass')]:
        text=re.sub(r'\b'+de+r'\b',en,text)
    text=text.replace('plattierte','clad').replace('Al-nickel-bronze','aluminium-nickel bronze').replace('916 2 / 3 er gold','916⅔‰ gold').replace('916 2/3‰ gold','916⅔‰ gold')
    text=text.replace('Nickel-brass','nickel brass').replace('Aluminium-bronze','aluminium bronze')
    return text

def protect(text):
    protected={}
    def sub(match):
        token=f'ZXQ{len(protected):04d}QXZ'; protected[token]=match.group(0);return token
    # Inscriptions and numerals must survive machine translation byte-for-byte.
    text=re.sub(r'"[^"\n]+"|„[^“\n]+“|\d[\d.,]*(?:\s*/\s*\d[\d.,]*)?',sub,text)
    return text,protected

def polish(text, technical=False):
    # Work outside quoted inscriptions only.
    parts=re.split(r'("[^"\n]+"|„[^“\n]+“)',text)
    for index in range(0,len(parts),2):
        value=glossary(parts[index])
        value=re.sub(r'\btranscriptions?\b|\btranscripts?\b','surrounding inscription',value,flags=re.I)
        value=re.sub(r'\bvalue information\b|\bindication of value\b|\bvalue indication\b','denomination',value,flags=re.I)
        if technical:
            value=material(value)
            value=re.sub(r'\b(?:Embossing direction|the alignment|die alignment):','Die alignment:',value,flags=re.I)
            value=re.sub(r'\bhead turning\b','opposed dies',value,flags=re.I)
            value=re.sub(r'\bsideways\b','aligned dies',value,flags=re.I)
            value=re.sub(r'\bEdition:','Mintage:',value,flags=re.I)
            value=re.sub(r'\bfluted\b','reeded',value,flags=re.I)
            value=re.sub(r'\bsmooth\b','plain',value,flags=re.I)
            value=re.sub(r'\bAl Bro\b','aluminium bronze',value)
        parts[index]=value
    return ''.join(parts)

local=threading.local()
def request_translation(text):
    if not hasattr(local,'session'):local.session=requests.Session()
    for attempt in range(4):
        try:
            r=local.session.get('https://translate.googleapis.com/translate_a/single',params={'client':'gtx','sl':'de','tl':'en','dt':'t','q':text},timeout=60)
            r.raise_for_status();return ''.join(part[0] or '' for part in r.json()[0])
        except Exception:
            if attempt==3:raise
            time.sleep(2**attempt)

def translate_batch(batch):
    placeholders={}; lines=[]
    for index,text in enumerate(batch):
        prepared,mapping=protect(text);placeholders[index]=mapping
        lines.append(f'[FP{index:04d}] {prepared}')
    result=request_translation('\n'.join(lines))
    matches=list(re.finditer(r'\[\s*FP\s*(\d+)\s*\]',result,re.I))
    parsed={}
    for j,m in enumerate(matches):parsed[int(m.group(1))]=result[m.end():matches[j+1].start() if j+1<len(matches) else len(result)].strip()
    output={}
    for i,text in enumerate(batch):
        value=parsed.get(i)
        if not value:
            prepared,mapping=protect(text);value=request_translation(prepared);placeholders[i]=mapping
        value=glossary(value)
        value=re.sub(r'\btranscription\b','surrounding inscription',value,flags=re.I)
        if text.startswith('Motivseite:'): value='Design side: '+value.split(':',1)[-1].strip()
        if text.startswith('Wertseite:'): value='Value side: '+value.split(':',1)[-1].strip()
        for token,original in placeholders[i].items():
            value,n=re.subn(re.escape(token),lambda _:original,value,flags=re.I)
            if n==0:raise ValueError(f'Protected inscription or number lost: {text}')
        # A final terminology pass catches untranslated source labels.
        output[text]=value
    return output

def main():
    data=json.loads(DATA.read_text(encoding='utf8'))
    cache=json.loads(CACHE.read_text(encoding='utf8')) if CACHE.exists() else {}
    texts=set()
    for coin in data['coins']:
        original=coin.get('originalGerman') or {k:coin[k] for k in ('country','title','material','technical','occasion','catalogue','description','notes')}
        coin['originalGerman']=original
        for key in ('technical','occasion','notes'):
            if original[key] and not (key=='notes' and coin.get('summaryOnly')):texts.add(original[key])
        texts.update(original['description'])
    pending=sorted(texts-cache.keys()); batches=[]; batch=[]; length=0
    for text in pending:
        if length+len(text)>3300 and batch:batches.append(batch);batch=[];length=0
        batch.append(text);length+=len(text)+25
    if batch:batches.append(batch)
    print(f'{len(texts)} unique texts, {len(pending)} uncached, {len(batches)} batches',flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        for i,result in enumerate(pool.map(translate_batch,batches)):
            cache.update(result);CACHE.write_text(json.dumps(cache,ensure_ascii=False,indent=2),encoding='utf8')
            print(f'Translated batch {i+1}/{len(batches)} ({len(cache)} texts cached)',flush=True)
    quote_pattern=r'"[^"\n]+"|„[^“\n]+“'
    for original,value in list(cache.items()):
        quotes=re.findall(quote_pattern,original)
        translated_quotes=re.findall(quote_pattern,value)
        if len(quotes)==len(translated_quotes):
            it=iter(quotes);value=re.sub(quote_pattern,lambda _:next(it),value)
        value=value.replace('the alignment: sideways','Die alignment: aligned dies').replace('die alignment: sideways','Die alignment: aligned dies')
        cache[original]=value
    CACHE.write_text(json.dumps(cache,ensure_ascii=False,indent=2),encoding='utf8')
    technical_texts={c['originalGerman']['technical'] for c in data['coins']}
    for original,value in list(cache.items()):cache[original]=polish(value,original in technical_texts)
    CACHE.write_text(json.dumps(cache,ensure_ascii=False,indent=2),encoding='utf8')
    for c in data['countries']:
        de=c.get('nameGerman',c['name']);c['nameGerman']=de;c['name']=COUNTRIES.get(de,de)
    for c in data['coins']:
        de=c['originalGerman'];c['country']=COUNTRIES.get(de['country'],de['country'])
        c['title']=glossary(de['title']);c['material']=material(de['material'])
        for key in ('technical','occasion','notes'):
            c[key]=(de[key] if key=='notes' and c.get('summaryOnly') else cache.get(de[key],de[key]))
        c['catalogue']=glossary(de['catalogue']);c['description']=[cache[t] for t in de['description']]
        for image in c['images']:
            image['altGerman']=image.get('altGerman',image['alt']);image['alt']=glossary(image['altGerman'])
    data['countries'].sort(key=lambda c:c['name'])
    data['translation']={'language':'en','sourceLanguage':'de','method':'Google machine translation with a numismatic glossary; country names mapped explicitly. Original German retained.','date':'2026-11-22','cachedTexts':len(cache)}
    DATA.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    print(f'English edition complete: {len(data["coins"])} records, {len(data["countries"])} country names.',flush=True)
if __name__=='__main__':main()
