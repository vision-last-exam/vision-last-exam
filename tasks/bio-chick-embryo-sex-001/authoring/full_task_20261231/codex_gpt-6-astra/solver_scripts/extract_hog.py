from pathlib import Path
import cv2,numpy as np,json,time
cv2.setNumThreads(1)
meta=json.load(open('metadata.json'));im=np.load('images128.npy');ids=sorted(set(m['egg'] for m in meta));ei={e:i for i,e in enumerate(ids)}
y=np.array([next(m['label'] for m in meta if m['egg']==e) for e in ids]);groups=np.array([next(m['group'] for m in meta if m['egg']==e) for e in ids])
H=cv2.HOGDescriptor((128,128),(32,32),(16,16),(16,16),9)
hog=[];hoginv=[];pixels=[]
for i,m in enumerate(meta):
 z=im[i];hog.append(H.compute(z).ravel())
 hi=[];pix=[]
 for k in range(8):
  a=np.rot90(z,k%4)
  if k>=4:a=np.fliplr(a)
  a=np.ascontiguousarray(a)
  hi.append(H.compute(a).ravel())
  a=cv2.resize(a,(32,32),interpolation=cv2.INTER_AREA).astype(float)
  pix.append((a-a.mean())/(a.std()+1))
 hoginv.append(np.mean(hi,axis=0))
 pixels.append(np.r_[pix[0].ravel(),np.mean(pix,axis=0).ravel()])
for name,features in [('hog',hog),('hoginv',hoginv),('pixels',pixels)]:
 features=np.array(features);X=np.full((len(ids),4,features.shape[-1]),np.nan,dtype=np.float32)
 for e in ids:
  for k,(s,v) in enumerate([(s,v) for s in ['HH19','HH25'] for v in ['heart','wide']]):
   rows=[j for j,m in enumerate(meta) if m['egg']==e and m['stage']==s and m['view']==v and im[j].mean()>1]
   if rows:X[ei[e],k]=features[rows].mean(0)
 np.savez_compressed(f'egg_{name}.npz',X=X,y=y,groups=groups,ids=ids,names=[f'{name}_{i}' for i in range(features.shape[-1])])
 print(name,X.shape,flush=True)
