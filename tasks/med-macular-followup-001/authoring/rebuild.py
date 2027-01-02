"""Rebuild frames and the single answer, Python 3.11 + Pillow.
Point the first argument at the extracted FOCTAIR root, the second at an empty directory.
The third argument selects the reference case, documented in derivation.md.
"""
from PIL import Image,ImageChops
import csv,sys,json,random,hashlib
from pathlib import Path as P
root,dst=map(P,sys.argv[1:3])
idx=int(sys.argv[3])
asc=sorted((int(row[0].split('_')[0]),row[0].split('_')[1]) for row in csv.reader((root/'categories.csv').read_text(encoding='utf-8-sig').splitlines()) if row[0].strip().endswith('_ENF'))
assert len(set(asc))==len(asc)==55 and all((idx,t) in asc for t in ('INICIAL','FINAL'))
random.Random(328049).shuffle(asc)
src=root/'images'
f=dst/'environment/assets'
f.mkdir(parents=True,exist_ok=True)
def png(p,name):
 with Image.open(p) as a:
  im=a.convert('RGB')
  if name.startswith('dye'):
   # A scale annotation lies outside the circular exposure in the bottom left corner.
   im.paste((0,0,0),(0,1476,112,1536))
  bands=im.split()
  if ImageChops.difference(bands[0],bands[1]).getbbox() is None and ImageChops.difference(bands[0],bands[2]).getbbox() is None:
   im=bands[0]
  clean=Image.frombytes(im.mode,im.size,im.tobytes())
  clean.save(f/name,compress_level=6)
for j,(k,t) in enumerate(asc,1):
 png(src/str(k)/f'{t} 3X3 SUPERF ENF.png',f'field_{j:02d}.png')
png(src/str(idx)/'AGF INICIAL ENF.png','dye_A.png')

(dst/'tests').mkdir(exist_ok=True)
(dst/'tests/gt.json').write_text(json.dumps({'field':asc.index((idx,'INICIAL'))+1})+'\n')
print(asc)
