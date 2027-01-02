import numpy as np,json,sys
f=sys.argv[1];out=sys.argv[2]
d=np.load(f);meta=json.load(open('metadata.json'));im=np.load('images128.npy',mmap_mode='r');good=im.mean(axis=(1,2))>1
x=d['X'];ids=sorted(set(m['egg'] for m in meta));ei={e:i for i,e in enumerate(ids)}
y=np.array([next(m['label'] for m in meta if m['egg']==e) for e in ids]);groups=np.array([next(m['group'] for m in meta if m['egg']==e) for e in ids])
X=np.full((len(ids),4,x.shape[-1]),np.nan,dtype=np.float32)
for e in ids:
 for k,(s,v) in enumerate([(s,v) for s in ['HH19','HH25'] for v in ['heart','wide']]):
  rows=[j for j,m in enumerate(meta) if m['egg']==e and m['stage']==s and m['view']==v and good[j]]
  if rows:X[ei[e],k]=np.nanmean(x[rows],axis=0)
np.savez_compressed(out,X=X,y=y,groups=groups,ids=ids,names=d['names'])
print(out,X.shape,flush=True)
