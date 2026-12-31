"""Simulated salvage register. Source crops are from MS.ARA.1943."""
import cv2 as cv,numpy as np,random,json,sys
from pathlib import Path
src,dest=map(Path,sys.argv[1:])
dest.mkdir(parents=True,exist_ok=False)
N=16;W=96;H=160
rng=random.Random(480013);sensor=np.random.default_rng(10384)
ids=list(range(1,N*N));rng.shuffle(ids);ids=[0]+ids
loss=[2]*256
pages=[cv.resize(cv.imread(str(src/f'{p}.jpg'),0),(N*W,N*H),interpolation=cv.INTER_AREA).astype('f') for p in 'AB']
sides=[a-.15*cv.GaussianBlur(np.maximum(0,209-b[:,::-1]),(5,5),.73) for a,b in (pages,pages[::-1])]
pool=[];order=random.Random(12312027)
for slot,u in enumerate(ids):
 r,c=divmod(u,N)
 rng.randrange(4) if slot else 0
 for k in (0,1):
  if k==loss[slot]:continue
  x=(c if k==0 else N-1-c)*W
  tile=sides[k][r*H:(r+1)*H,x:x+W].copy()
  rot=order.randrange(2) if pool else 0
  if rot:tile=tile[::-1,::-1]
  M=cv.getRotationMatrix2D(((W-1)/2,(H-1)/2),rng.uniform(-.29,.29),rng.uniform(1,1.006))
  M[:,2]+=sensor.uniform(-.45,.45,2)
  a=cv.warpAffine(tile,M,(W,H),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
  a=np.clip(a*rng.uniform(.97,1.03)+sensor.normal(0,1.5,a.shape),0,255).round().astype('uint8')
  pool.append((u,k,rot,a))
head=pool.pop(0);order.shuffle(pool);pool.insert(0,head)
sheet=np.zeros((32*H,16*W),'uint8')
gt=np.zeros((256,2),'int32')
for i,(u,k,rot,a) in enumerate(pool):
 r,c=divmod(i,16);sheet[r*H:r*H+H,c*W:c*W+W]=a
 gt[u,k]=i+1
cv.imwrite(str(dest/'folio.jpg'),sheet,[cv.IMWRITE_JPEG_QUALITY,93])
(dest/'layout.json').write_text(json.dumps(gt.reshape(16,16,2).tolist())+'\n')
(dest/'positions.json').write_text(json.dumps([x[:3] for x in pool]))
