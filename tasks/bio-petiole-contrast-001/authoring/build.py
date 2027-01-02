from pathlib import Path
T=Path(__file__).resolve().parents[1]
A=T/'environment/assets'
import json,os
from fractions import Fraction
from pathlib import Path
import cv2,numpy as np
from PIL import Image
d=Path(os.getenv('VINE','data/19476729/decoded/nsd_images_annotations'))
files=sorted((d/'images').glob('*.tiff'))
assert len(files)==42
order=np.random.default_rng(826581).permutation(len(files))
area=[]
cv2.setNumThreads(1)
for i,j in enumerate(order,1):
 f=files[j]
 r=cv2.imread(str(f),cv2.IMREAD_UNCHANGED)
 m=np.load(d/'semantic_masks'/(f.stem+'_mask.npy'),allow_pickle=False)
 assert r.shape==m.shape==(2560,2560)
 a=cv2.resize(r.astype('float32'),(800,800),interpolation=cv2.INTER_AREA)
 b=np.rint(np.clip(128+a*4,0,255)).astype(np.uint8)
 Image.fromarray(b).save(A/f'section{i:02d}.png')
 v=np.bincount(m.ravel(),minlength=256).tolist()
 if v[5]+v[6] and v[4]+v[7]:
    area.append((Fraction(v[5],v[5]+v[6])-Fraction(v[7],v[4]+v[7]),i))
ranking=sorted(area,reverse=True)
print('top',ranking[:5])
assert ranking[0][0]>ranking[1][0]
(T/'tests/gt.json').write_text(json.dumps({'section':ranking[0][1]})+'\n')
