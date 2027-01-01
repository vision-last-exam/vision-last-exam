"""Compile a mark-to-base index directly from ALTO and graphematic text."""
from pathlib import Path as P
import sys,shutil,json,xml.etree.ElementTree as E
from PIL import Image
out=P(sys.argv[1]);out.mkdir(exist_ok=True,parents=True)
src=P(sys.argv[2]) if len(sys.argv)>2 else P(__file__).resolve().parent
if not (src/'10.xml').exists():src=src/'sample'
pages=[('10','A',(470,2600,3670,3480),[12,13,14,15]),('12','B',(455,613,3630,1350),[0,1,2,3])]
strokes={'ꝑ':'p','ꝙ':'q','ł':'l','ẜ':'s'}
marks={'̃':'M','̾':'M','᷑':'M','ͣ':'V','ͥ':'V','ͧ':'V','ͦ':'V','ͤ':'V','⁊':'E','ꝯ':'C','ꝰ':'U','':'D','ꝵ':'R'}
def compile_line(t):
 s='';events=[]
 for c in t.lower():
  if c in strokes:s+=strokes[c];events.append([len(s),'S'])
  elif c in marks:events.append([len(s),marks[c]])
  elif c.isascii() and c.isalnum():s+=c.replace('j','i').replace('v','u')
  else:assert c in ' .,:',repr(c)
 return s,events
def context(s,k,c):
 return ('__'+s[:k])[-2:]+c+(s[k:]+'__')[:2]
gt=[];anchors=[];info=[];prompts=[]
for page,name,(l,t,r,b),indices in pages:
 img=out/(name+'.jpg')
 if not (src/img.name).exists() and not (src/(page+'.jpg')).exists():shutil.copyfile(P(__file__).resolve().parents[1]/'environment/assets'/img.name,img)
 elif (src/img.name).exists():shutil.copyfile(src/img.name,img)
 else:
  im=Image.open(src/(page+'.jpg'));assert im.size==(4100,5382)
  im=im.crop((l,t,r,b)).convert('L');im.info.clear();im.save(img,quality=76,optimize=True)
 assert Image.open(img).size==(r-l,b-t) and not Image.open(img).getexif()
 root=E.parse(src/(page+'.xml'));lines=root.findall('.//{*}TextLine')
 assert root.find('.//{*}fileName').text==f'6025_00{page}-0.jpg'
 txt=(src/(page+'.txt')).read_text().splitlines()
 for i in indices:
  row=lines[i];text=row.find('{*}String').get('CONTENT');assert text==txt[i]
  key,marks_here=compile_line(text);gt.append([context(key,k,c) for k,c in marks_here])
  anchors.append([k for k,c in marks_here])
  a=list(map(int,row.get('BASELINE').split()))
  x1,y1,x2,y2=a[0]-l,a[1]-t,a[-2]-l,a[-1]-t
  assert 0<x1<x2<r-l and 0<min(y1,y2)<=max(y1,y2)<b-t
  prompts.append(f'{len(gt)}. {name} ({x1},{y1}) to ({x2},{y2})')
  info.append(f"|{len(gt)}|{page}|{i+1}|{row.get('ID')}|{text}|{key}|"+' '.join(gt[-1])+'|')
N=sum(map(len,gt))
assert N==81
(out/'gt.json').write_text(json.dumps(gt))
(out/'anchors.json').write_text(json.dumps(anchors))
