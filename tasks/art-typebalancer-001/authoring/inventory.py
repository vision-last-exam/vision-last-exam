from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
import zipfile,random
from functools import lru_cache
@lru_cache(None)
def font(name,S):
 return ImageFont.truetype('sources/'+name+'.ttf',S)
def draw(char,name,S=116):
 f=font(name,S)
 im=Image.new('L',(2*S,2*S))
 ImageDraw.Draw(im).text((S,S),char,font=f,fill=255,anchor='mm')
 box=im.getbbox()
 if box:return im.crop(box)
def sets():
 ps,pt={},{}
 for s in zipfile.ZipFile('sources/Unihan.zip').read('Unihan_Variants.txt').decode().splitlines():
  if not s or s.startswith('#'):continue
  a,k,b=s.split('\t')
  if k in ('kTraditionalVariant','kSimplifiedVariant') and len(b.split())==1:
   (pt if k=='kTraditionalVariant' else ps)[chr(int(a[2:],16))]=chr(int(b[2:],16))
 ts=[]
 for t,s in sorted(ps.items()):
  if pt.get(s)==t and s!=t and all(0x4e00<=ord(c)<0xa000 for c in [s,t]):ts.append((t,s))
 for name,idx in [('qiji',0),('Zhi',1)]:
  seen=set()
  missing=draw('\u0378',name)
  if missing:seen.add(missing.tobytes())
  out=[]
  for p in ts:
   im=draw(p[idx],name)
   if im and im.tobytes() not in seen:
    out.append(p)
    seen.add(im.tobytes())
  ts=out
 return ts
if __name__=='__main__':
 pairs=sets()
 print(len(pairs))
 Path('inventory.txt').write_text('\n'.join(''.join(p) for p in pairs)+'\n')
 for b in range(0,len(pairs),100):
  page=Image.new('L',(1700,1000),255)
  for i,p in enumerate(pairs[b:b+100]):
   x=i%10*170
   y=i//10*100
   ImageDraw.Draw(page).rectangle((x,y,x+169,y+98),outline=210)
   for k,name in enumerate(['qiji','Zhi']):
    im=draw(p[k],name);im.thumbnail((76,76))
    page.paste(0,(x+4+k*82,y+7,x+4+k*82+im.width,y+7+im.height),im)
   ImageDraw.Draw(page).text((x+3,y+83),str(b+i),fill=45)
  page.save('inspect'+str(b//100)+'.png')
