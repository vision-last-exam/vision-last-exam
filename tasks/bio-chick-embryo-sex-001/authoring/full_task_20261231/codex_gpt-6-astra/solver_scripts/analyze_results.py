import json, numpy as np
from pathlib import Path
from sklearn.metrics import roc_auc_score
from sklearn.linear_model import LogisticRegression,Ridge
from sklearn.model_selection import StratifiedKFold,cross_val_predict
z=np.load('egg_features.npz');y=z['y'];y=y[y>=0]
sources={}
for fn in ['feature_results.json','kernel_results.json','shape_results.json','hoginv_results.json','tree_results.json','normalized_results.json','group_results.json']:
 if not Path(fn).exists():continue
 d=json.load(open(fn));sources[fn]=d
 ranked=sorted(d['results'],key=lambda n:d['results'][n]['auc'],reverse=True)
 print(fn,'BEST',[(n,round(d['results'][n]['auc'],4)) for n in ranked[:5]])

def ensemble(items, label):
 oof=[];pred=[]
 for fn,name in items:
  r=sources[fn]['results'][name];a=np.array(r['oof']);b=np.array(r['pred']);scale=a.std()
  oof.append((a-a.mean())/scale);pred.append((b-a.mean())/scale)
 oo=np.mean(oof,axis=0);pp=np.mean(pred,axis=0);g=np.array(next(iter(sources.values()))['query_groups'])
 diff=np.array([pp[g==f'pair_{i}/A'].mean()-pp[g==f'pair_{i}/B'].mean() for i in range(1,6)])
 se=np.array([np.sqrt(pp[g==f'pair_{i}/A'].var(ddof=1)/30+pp[g==f'pair_{i}/B'].var(ddof=1)/30) for i in range(1,6)])
 print(label,'AUC',roc_auc_score(y,oo),'diff',np.round(diff,3),'z',np.round(diff/se,3))
 return oo,pp
base=[('feature_results.json','logistic_all_C0.001'),('kernel_results.json','flat_quantile_lin_1'),('kernel_results.json','pooled_raw_lin_1')]
ensemble(base,'base')
shape=[('shape_results.json',n) for n in ['flat_log_lin_0.1','flat_log_lin_0.01','flat_raw_lin_0.1'] if n in sources['shape_results.json']['results']]
ensemble(shape,'shape')
ensemble(base+shape,'base_shape')
group=[]
if 'group_results.json' in sources:
 for s in ['hp','grad','lap','all','derivative']:
  for view in ['flat','pooled']:
   keys=[k for k in sources['group_results.json']['results'] if k.startswith(f'{s}_{view}_')]
   if not keys:continue
   n=max(keys,key=lambda k:sources['group_results.json']['results'][k]['auc']);group.append(('group_results.json',n))
 ensemble(group,'group')
 ensemble(base+shape+group,'combined')
