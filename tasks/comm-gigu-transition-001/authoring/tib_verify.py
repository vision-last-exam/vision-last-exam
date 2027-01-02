"""Args: folder of the 22 Unicode PAGE XML files for group I2KG229031, and the OCR transcriptions folder."""
import xml.etree.ElementTree as E
from pathlib import Path as P
import sys,math,collections,re
cnt=[]
n_eq=0
for f in sorted(P(sys.argv[1]).glob('I2KG229031*.xml')):
 lines=E.parse(f).findall('.//{*}TextLine')
 texts=[]
 for idx,l in enumerate(lines):
  key=re.search(r'readingOrder \{index:(\d+);',l.get('custom',''))
  assert int(key[1])==idx
  s=l.findtext('{*}TextEquiv/{*}Unicode') or ''
  texts.append(s)
 if f.stem.endswith('0007'):
  assert len(texts)==10
  texts[3:5]=[texts[3]+texts[4]]
 for idx,s in enumerate(texts):
  t=(P(sys.argv[2])/f'{f.stem}_{idx}.txt').read_text()
  n_eq+=int(s==t)
  filt=lambda x:re.sub('[^\u0f72\u0f80]','',x)
  assert filt(s)==filt(t),(f,idx,s[:14])
  cnt.append([filt(s).count(v)for v in 'ིྀ'])
assert len(cnt)==197
def f(a,b):
 return sum(k*math.log(k/(a+b))for k in (a,b) if k)
def opt(c):
 a,b=map(sum,zip(*c))
 x,y=0,0
 out=[]
 for k,(u,v)in enumerate(c,1):
  x+=u;y+=v
  if min(x+y,a+b-x-y)>=50:out.append((f(x,y)+f(a-x,b-y)-f(a,b),-k))
 return sorted(out,reverse=True)
r=opt(cnt);w=-r[0][1]
print('identical raw lines',n_eq,'identical orientation runs',len(cnt),'first',r[:3])
print('summed counts',[[sum(x)for x in zip(*a)] for a in (cnt[:w],cnt[w:])])
for label,edits in [('flip',[(1,-1),(-1,1)]),('drop',[(-1,0),(0,-1)]),('add',[(1,0),(0,1)])]:
 hist=collections.Counter()
 for j,(x,y)in enumerate(cnt):
  for dx,dy in edits:
   if min(x+dx,y+dy)<0:continue
   h=-opt(cnt[:j]+[[x+dx,y+dy]]+cnt[j+1:])[0][1]
   hist[h]+=(y if dy<0 else x if dx<0 else 1)
 print(label,hist)
