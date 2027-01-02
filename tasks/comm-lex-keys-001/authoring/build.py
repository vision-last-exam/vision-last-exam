from pathlib import Path
T=Path(__file__).resolve().parents[1]
A=T/'environment/assets'
from pathlib import Path
import os,zipfile,re,collections,json,xml.etree.ElementTree as ET
z=zipfile.ZipFile(os.environ.get('LEXZIP','data/7537204/Wien_ONB_Cod_2160_version2.zip'))
count=collections.Counter()
for n in range(323,327):
 jpg,=[s for s in z.namelist() if s.endswith(f'-{n:04d}.jpg')]
 xml,=[s for s in z.namelist() if '/page/'in s and s.endswith(f'-{n:04d}.xml')]
 (A/f'page{n-322}.jpg').write_bytes(z.read(jpg))
 for i,line in enumerate(ET.fromstring(z.read(xml)).findall('.//{*}TextLine')):
  s=(line.findtext('{*}TextEquiv/{*}Unicode')or'').strip()
  key=re.match(r'^([ivxlcIVXLC]+)\.?\s',s)
  if key:
   v=key.group(1).upper()
   if n==323 and i==0:v='I'
   count[v]+=1
assert sum(count.values())==131
keys=sorted(v for v,times in count.items()if times>1)
(T/'tests/gt.json').write_text(json.dumps({'keys':keys})+'\n')
