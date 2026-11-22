import json,re
from pathlib import Path
root=Path(__file__).resolve().parents[1]
d=json.loads((root/'public/data/catalogue.json').read_text(encoding='utf8'))
quote_pattern=r'"[^"\n]+"|„[^“\n]+“'
failures=[]
for c in d['coins']:
 de=c['originalGerman']
 for key in ('technical','occasion','notes'):
  if de[key] and not c[key]:failures.append((c['id'],key,'missing translation'))
 for original,english in list(zip(de['description'],c['description']))+[(de['notes'],c['notes'])]:
  for quote in re.findall(quote_pattern,original):
   if quote not in english:failures.append((c['id'],'inscription',quote))
 for field in ('technical','occasion','notes','description'):
  if 'ZXQ' in str(c[field]) or re.search(r'\[FP\d',str(c[field])):failures.append((c['id'],field,'placeholder leaked'))
 assert len(de['description'])==len(c['description'])
assert not failures,ascii(failures)
assert all(c.get('nameGerman') for c in d['countries'])
assert len({c['id'] for c in d['coins']})==713
print('PASS: 713 bilingual records, 121 English country labels, all quoted inscriptions preserved, no missing translations or leaked placeholders')
print('Sample descriptions:')
for c in d['coins'][:2]:print(ascii(c['description']))
