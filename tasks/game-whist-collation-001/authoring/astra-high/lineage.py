"""Read the 1894 competition pages and identify all diagram packets by their ink.
python lineage.py TASK_ROOT ORIGINAL_PDF
Requires pdftoppm, Pillow, NumPy. Reads only a pinned historical source, without the permutation seed.
"""
from pathlib import Path
import csv,subprocess,hashlib,json,io,sys,itertools
from collections import Counter
from PIL import Image
import numpy as np
base,pdf=map(Path,sys.argv[1:3]);media=base/'environment/assets';records=base/'authoring'
assert hashlib.sha256(pdf.read_bytes()).hexdigest()=='7465091b1077209ba0f3b40fbcf10d158d79e7ff1bc90ecbd8ed8ecafea18c55'
def parse(f):return [s.split() for s in (records/f).read_text().splitlines()]
centers=iter((int(x),int(y)) for x,y in parse('coordinates.txt'))
def per_tile(a):
    assert a.shape==(872,704)
    return tuple(hashlib.sha256(b.tobytes()).digest() for b in (a[:161,212:492],a[161:711],a[711:,212:492]))
def opening(a):return hashlib.sha256(a.tobytes()).digest()
groups={}
for f in media.glob('*.png'):
    a=np.asarray(Image.open(f));assert a.ndim==2
    if f.name.startswith('R'):sig=opening(a)
    else:
        blocks=np.split(a,len(a)//872)
        for b in blocks:
            assert all((b[i:i+161,j:j+212]==255).all() for i,j in itertools.product([0,711],[0,492]))
        sig=tuple(map(per_tile,blocks))
    assert sig not in groups
    groups[sig]=f.stem
assert len(groups)==323
packet={};tile_count=0
for pg in range(177,321):
    data=subprocess.check_output(['pdftoppm','-gray','-r','600','-singlefile','-f',str(pg),'-l',str(pg),str(pdf)])
    raster=np.asarray(Image.open(io.BytesIO(data)))
    board,part=divmod(pg-177,4)
    if board and not part:
        x,y=next(centers)
        assert groups.pop(opening(raster[y:y+124,x:x+1868]))=='R%02d'%board
    for table in [0,1]:
        sign=[]
        for i in range((2,4,4,3)[part]):
            x,y=next(centers)
            sign.append(per_tile(raster[y-436:y+436,x-352:x+352]))
            tile_count+=1
        key=groups.pop(tuple(sign))
        if not board:
            assert key=='k%d%d'%(table,part)
            continue
        assert key[0]=='ABCDEFGH'[4*table+part]
        packet[board,key[0]]=int(key[1:])
assert next(centers,None) is None and len(groups)==0
assert tile_count==936 and len(packet)==280
assert all(packet[n,'A']==n for n in range(1,36))
mapping=[[packet[n,l] for l in 'BCDEFGH'] for n in range(1,36)]
print(json.dumps(dict(images=323,pages=144,crosses=tile_count,packets=mapping),indent=2))
