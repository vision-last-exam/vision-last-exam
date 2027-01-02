import numpy as np,json,re
from pathlib import Path
z=np.load('image_features.npz');x=z['X'];names=z['names'];lookup={n:i for i,n in enumerate(names)}
meta=json.load(open('metadata.json'));im=np.load('images128.npy',mmap_mode='r');good=im.mean(axis=(1,2))>1
ids=sorted(set(m['egg'] for m in meta));ei={e:i for i,e in enumerate(ids)}
y=np.array([next(m['label'] for m in meta if m['egg']==e) for e in ids]);groups=np.array([next(m['group'] for m in meta if m['egg']==e) for e in ids])
columns=[];cn=[]
# Explicit ratios cancel exposure and compare vessel widths across scales.
for a,n in enumerate(names):
 match=re.match(r'(hp|grad|ridge|lap)([\d.]+)_r(\d+)_(\d+)$',n)
 if match:
  fam,scale,region,stat=match.groups();scale=float(scale);stat=int(stat);region=int(region)
  if stat not in [0,1,2,5,7,9,10]:continue
  if stat==10:
   columns.append(x[:,a]);cn.append(n);continue
  for dn in ['intensity_r0_0','intensity_r0_1','hp0.7_r0_1','hp11.2_r0_9']:
   d=x[:,lookup[dn]];d=np.maximum(d,np.nanmedian(d)*.05)
   columns.append(x[:,a]/d);cn.append(n+'/'+dn)
  if scale>0.7 and stat in [0,1,2,7,9] and (fam in ['grad','ridge'] or stat in [1,2,9]):
   prev={1.4:'0.7',2.8:'1.4',5.6:'2.8',11.2:'5.6',22.4:'11.2'}[scale]
   dn=f'{fam}{prev}_r{region}_{stat}'
   d=x[:,lookup[dn]];d=np.maximum(d,np.nanmedian(d)*.05+1e-6)
   columns.append(x[:,a]/d);cn.append(n+'/'+dn)
 elif n.startswith('intensity'):
  stat=int(n.split('_')[-1])
  if stat in [0,1,2,5,7,9,10]:
   d=np.maximum(x[:,lookup['intensity_r0_0']],1)
   columns.append(x[:,a]/d if stat!=10 else x[:,a]);cn.append(n+'_rel')
 elif n.startswith(('density','shape','lbp','anisotropy')):
  columns.append(x[:,a]);cn.append(n)
features=np.stack(columns,axis=1)
X=np.full((len(ids),4,features.shape[-1]),np.nan,dtype=np.float32)
for e in ids:
 for k,(s,v) in enumerate([(s,v) for s in ['HH19','HH25'] for v in ['heart','wide']]):
  rows=[j for j,m in enumerate(meta) if m['egg']==e and m['stage']==s and m['view']==v and good[j]]
  if rows:X[ei[e],k]=np.nanmean(features[rows],axis=0)
np.savez_compressed('egg_normalized.npz',X=X,y=y,ids=ids,groups=groups,names=cn)
print(X.shape,flush=True)
