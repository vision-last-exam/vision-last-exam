from pathlib import Path as P
import json,sys,unicodedata as U,xml.etree.ElementTree as ET
def clean(t):
 tab=str.maketrans('أإآؤئيىة','اااويييه')
 return ''.join(c for c in U.normalize('NFD',t.translate(tab)) if U.category(c).startswith('L')and c!='ـ')
def load(src):
 pages=[]
 for f in ['311387','311388']:
  root=ET.parse(src/(f+'.xml'))
  zone,=[q for q in root.findall('.//{*}TextRegion')if q.get('custom')=='structure {type:MainZone;}']
  lines=[line.findtext('{*}TextEquiv/{*}Unicode') for line in zone.findall('{*}TextLine')]
  assert len(lines)==35
  pages.append(lines)
 return pages
def index(pages,w):
 return [[i+1 for i,t in enumerate(p)if clean(w) in clean(t)]for p in pages]
if __name__=='__main__':
 d=P(__file__).resolve().parents[1]
 p=load(P(sys.argv[1]))
 queries=[line.split('. ',1)[1]for line in (d/'instruction.md').read_text().splitlines()if line[:1].isdigit()]
 print(json.dumps(dict(register=json.loads((d/'authoring/layout.json').read_text()),index=[index(p,x)for x in queries])))
