from pathlib import Path
T=Path(__file__).resolve().parents[1]
A=T/'environment/assets'
from pathlib import Path
import os,zipfile,xml.etree.ElementTree as ET,json
from PIL import Image
d=Path(os.getenv('SERTO','data/14714089'))
arc=zipfile.ZipFile(d/'page.zip')
stream=''
marks={'\u0308':'S','\u0307':'U','\u0323':'D'}
for file,name,start,end in [('0003_00000018','a',0,17),('0004_00000019','b',3,21)]:
 p,=[p for p in arc.namelist()if p.endswith('/'+file+'.xml')or p==file+'.xml']
 page=ET.fromstring(arc.read(p)).find('.//{*}Page')
 raw=[(q.findtext('{*}TextEquiv/{*}Unicode') or '',q)for q in page.findall('.//{*}TextLine')]
 lines=[(s,q)for s,q in raw if s.strip()]
 if name=='a':catch=lines[end][0]
 else:assert lines[start][0].startswith(catch)
 for s,q in lines[start:end]:
  assert 'unclear' not in q.get('custom','')
  stream+=''.join(marks[c]for c in s if c in marks)
 im=Image.open(d/(file+'.jpg')).convert('RGB');im.info.clear()
 im.save(A/(name+'.png'),compress_level=2)
(T/'tests/gt.json').write_text(json.dumps({'pointing':stream})+'\n')
