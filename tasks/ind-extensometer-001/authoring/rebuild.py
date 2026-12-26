import paint as P
import numpy as np,json,zlib,base64,sys
from pathlib import Path
from PIL import Image
t=Path(__file__).parents[1];assets=t/'environment/assets'
P.load('Follower')
angles=[(72,14,18),(105,139,31),(31,-67,27),(199,-29,23),(10,46,-23),(-68,2,77)]
def encode(a):
 edges=np.flatnonzero(np.diff(np.r_[0,a.ravel(),0]))
 edges[1::2]-=edges[::2]
 return edges.tolist()
parts=[12,9,14,4,1,13,10]
gt={}
rng=np.random.default_rng(3205)
for j,i in enumerate(parts,1):
 panel=Image.new('RGB',(1536,512))
 for q in range(3):
  img,_=P.render([i],rng.uniform(-180,180,3),1024)
  panel.paste(img.resize((512,512),Image.Resampling.LANCZOS),(q*512,0))
 assert np.array_equal(panel,Image.open(assets/f'part{j}.png'))
masks=[]
for j,a in enumerate(angles,1):
 im,ids=P.render(sorted(P.data),a,1536)
 assert np.array_equal(im,Image.open(assets/f'view{j}.png'))
 m=ids[1::3,1::3]
 masks.append(m)
 gt[str(j)]={str(k):encode(m==i+1) for k,i in enumerate(parts,1)}
assert gt==json.loads((t/'tests/gt.json').read_text())
print('13 images and 42 masks OK')
