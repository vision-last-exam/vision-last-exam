from pathlib import Path
T=Path(__file__).resolve().parents[1]
A=T/'environment/assets'
from pathlib import Path
import os,json
from PIL import Image
d=Path(os.getenv('NAMGYAL','data/14247731'))
lab=d/'transcriptions' if (d/'transcriptions').exists() else d
raw=d/'lines' if (d/'lines').exists() else d
rows=sorted(lab.glob('I2KG229031*.txt'),key=lambda f:tuple(map(int,f.stem[10:].split('_'))))
assert len(rows)==197
order=sorted({f.stem[:14] for f in rows})
assert len(order)==22
samples=[]
for ix,name in enumerate(order,1):
 r=[f for f in rows if f.stem[:14]==name]
 assert [int(f.stem.split('_')[1]) for f in r]==list(range(8 if ix==1 else 9))
 strips=[]
 for f in r:
  t=f.read_text('utf-8')
  samples.append((t.count(chr(0x0f72)),t.count(chr(0x0f80))))
  strips.append(Image.open(raw/f.with_suffix('.jpg').name).convert('L'))
 height=max(o.height for o in strips)+18
 sheet=Image.new('L',(max(o.width for o in strips),height*len(strips)),255)
 for j,strip in enumerate(strips):
  sheet.paste(strip,(0,j*height+9))
 sheet.save(A/f'{ix:02}.png',compress_level=6)
def ratio(obs):
 a=sum(s[0]for s in obs);b=sum(s[1]for s in obs)
 if a+b<50:return None
 return (a**a*b**b,(a+b)**(a+b))
best=0
for i in range(1,len(samples)):
 x=ratio(samples[:i]);y=ratio(samples[i:])
 if x is None or y is None:continue
 u,v=x[0]*y[0],x[1]*y[1]
 if not best or u*den>num*v:best=i;num,den=u,v
(T/'tests/gt.json').write_text(json.dumps(dict(boundary=best))+'\n')
