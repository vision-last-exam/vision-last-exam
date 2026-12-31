import json, warnings, numpy as np,time
from scipy.linalg import eigh
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score
warnings.filterwarnings('ignore')
z=np.load('egg_features.npz');X=z['X'].astype(float);y=z['y'];names=z['names'];groups=z['groups'];ids=z['ids'];train=y>=0;test=~train;yt=y[train]
folds=list(StratifiedKFold(5,shuffle=True,random_state=812).split(X[train],yt))
results={};alphas=[.01,.1,1,10,100]
selectors={}
for prefix in ['intensity','hp','grad','ridge','lap','anisotropy','density','shape','lbp']:
 selectors[prefix]=np.array([n.startswith(prefix) for n in names])
selectors['derivative']=np.array([n.startswith(('hp','grad','ridge','lap')) for n in names])
selectors['morphology']=np.array([n.startswith(('anisotropy','shape','density','lbp')) for n in names])
selectors['fine']=np.array([n.startswith(tuple(f'{p}{s}_' for p in ['hp','grad','ridge','lap','anisotropy'] for s in ['0.7','1.4','2.8'])) for n in names])
selectors['coarse']=np.array([n.startswith(tuple(f'{p}{s}_' for p in ['hp','grad','ridge','lap','anisotropy'] for s in ['5.6','11.2','22.4'])) for n in names])
selectors['skew']=np.array([n.endswith('_10') for n in names])
selectors['all']=np.ones(len(names),dtype=bool)
ref=X[train];mean=np.nanmean(ref,axis=0);sd=np.maximum(np.nanstd(ref,axis=0),1e-5);norm=np.clip((X-mean)/sd,-10,10)
for label,keep in selectors.items():
 for view in ['flat','pooled']:
  d=X[:,:,keep].reshape(len(X),-1) if view=='flat' else np.nanmean(norm[:,:,keep],axis=1)
  d=d[:,np.nanstd(d[train],axis=0)>1e-6]
  oof={a:np.zeros(len(yt)) for a in alphas};queries={a:[] for a in alphas}
  for tr,va in folds:
   imp=SimpleImputer();imp.fit(d[train][tr]);v=imp.transform(d);sc=StandardScaler().fit(v[train][tr]);v=np.clip(sc.transform(v),-10,10)
   tt=v[train][tr];vv=v[train][va];qq=v[test];p=tt.shape[1]
   k=tt@tt.T/p+1;kv=vv@tt.T/p+1;kq=qq@tt.T/p+1
   ev,ee=eigh(k,check_finite=False);c=ee.T@(yt[tr]*2-1)
   for a in alphas:
    w=ee@(c/(np.maximum(ev,0)+a));oof[a][va]=kv@w;queries[a].append(kq@w)
  for a in alphas:
   pr=np.mean(queries[a],axis=0);auc=roc_auc_score(yt,oof[a]);diff=[float(pr[groups[test]==f'pair_{i}/A'].mean()-pr[groups[test]==f'pair_{i}/B'].mean()) for i in range(1,6)]
   name=f'{label}_{view}_{a}';results[name]=dict(auc=auc,diffs=diff,oof=oof[a].tolist(),pred=pr.tolist())
  name=max([f'{label}_{view}_{a}' for a in alphas],key=lambda n:results[n]['auc']);r=results[name]
  print(name,'auc',round(r['auc'],4),'A-B',np.round(r['diffs'],4).tolist(),flush=True)
  json.dump(dict(results=results,train_ids=ids[train].tolist(),query_ids=ids[test].tolist(),query_groups=groups[test].tolist()),open('group_results.json','w'))
