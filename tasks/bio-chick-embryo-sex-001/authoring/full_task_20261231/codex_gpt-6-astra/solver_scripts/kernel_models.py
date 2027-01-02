import os,json,warnings,time,argparse
import numpy as np
from scipy.linalg import eigh
from scipy.special import expit
from sklearn.preprocessing import StandardScaler,QuantileTransformer
from sklearn.impute import SimpleImputer
from sklearn.model_selection import StratifiedKFold
from sklearn.metrics import roc_auc_score,accuracy_score,pairwise_distances
warnings.filterwarnings('ignore')
p=argparse.ArgumentParser();p.add_argument('--file',default='egg_features.npz');p.add_argument('--out',default='kernel_results.json');p.add_argument('--seed',type=int,default=812);a=p.parse_args()
z=np.load(a.file);X=z['X'].astype(np.float64);y=z['y'];groups=z['groups'];ids=z['ids'];train=y>=0;test=~train;yt=y[train];n=len(yt)
flat=X.reshape(len(X),-1)
keep=np.nanstd(flat[train],axis=0)>1e-6
flat=flat[:,keep]
folds=list(StratifiedKFold(5,shuffle=True,random_state=a.seed).split(X[train],yt))
results={}

def prep(allx,tr,mode):
 imp=SimpleImputer();v=imp.fit_transform(allx[train][tr]);r=imp.transform(allx)
 if mode=='log':
  scale=np.maximum(np.median(np.abs(v),axis=0),np.std(v,axis=0)*.05)
  scale=np.maximum(scale,1e-5)
  v=np.arcsinh(v/scale);r=np.arcsinh(r/scale)
 elif mode=='quantile':
  norm=QuantileTransformer(n_quantiles=min(200,len(v)),output_distribution='normal',random_state=0)
  norm.fit(v);r=norm.transform(r);v=norm.transform(v)
 std=StandardScaler().fit(v)
 return np.clip(std.transform(r),-10,10)

def run(data,mode,label):
 t=time.time(); predictions={};queries={}
 configs=[('lin',alpha) for alpha in [.001,.01,.1,1,10,100]]+[(gamma,alpha) for gamma in [.03,.1,.3,1,3] for alpha in [.01,.1,1,10]]
 for config in configs:predictions[config]=np.zeros(n);queries[config]=[]
 for fi,(tr,va) in enumerate(folds):
  xx=prep(data,tr,mode);trr=xx[train][tr];var=xx[train][va];qr=xx[test];ys=yt[tr]*2.-1
  p=trr.shape[1]
  K=trr@trr.T/p;Kv=var@trr.T/p;Kq=qr@trr.T/p
  dt=np.maximum(np.diag(K)[:,None]+np.diag(K)[None,:]-2*K,0)
  dv=np.maximum((var*var).sum(1)[:,None]/p+np.diag(K)[None,:]-2*Kv,0)
  dq=np.maximum((qr*qr).sum(1)[:,None]/p+np.diag(K)[None,:]-2*Kq,0)
  for gamma in ['lin',.03,.1,.3,1,3]:
   if gamma=='lin':k,kv,kq=K,Kv,Kq
   else:k,kv,kq=np.exp(-gamma*dt),np.exp(-gamma*dv),np.exp(-gamma*dq)
   # Include a constant kernel to fit the intercept.
   k=k+1;kv=kv+1;kq=kq+1
   ev,evec=eigh(k,check_finite=False);coef=evec.T@ys
   for gg,alpha in configs:
    if gg!=gamma:continue
    dual=evec@(coef/(np.maximum(ev,0)+alpha))
    predictions[gg,alpha][va]=kv@dual;queries[gg,alpha].append(kq@dual)
 for config,pred in predictions.items():
  pq=np.mean(queries[config],axis=0);auc=roc_auc_score(yt,pred)
  diff=[float(pq[groups[test]==f'pair_{i}/A'].mean()-pq[groups[test]==f'pair_{i}/B'].mean()) for i in range(1,6)]
  name=f'{label}_{mode}_{config[0]}_{config[1]}'
  results[name]=dict(auc=auc,diffs=diff,oof=pred.tolist(),pred=pq.tolist())
 ranked=sorted([(v['auc'],k,v['diffs']) for k,v in results.items() if k.startswith(label+'_'+mode+'_')],reverse=True)
 print(label,mode,'seconds',round(time.time()-t,1),flush=True)
 for auc,name,diff in ranked[:8]:print(name,'AUC',round(auc,4),'A-B',np.round(diff,4).tolist(),flush=True)
 json.dump(dict(results=results,train_ids=ids[train].tolist(),query_ids=ids[test].tolist(),query_groups=groups[test].tolist()),open(a.out,'w'))

for mode in ['raw','log','quantile']:run(flat,mode,'flat')
# Standardize the four stage/view blocks, then combine corresponding features.
ref=X[train];mean=np.nanmean(ref,axis=0);sd=np.nanstd(ref,axis=0);sd=np.maximum(sd,1e-5)
norm=(X-mean[None])/sd[None];norm=np.clip(norm,-10,10)
for label,data in [('pooled',np.nanmean(norm,axis=1)),('stages',np.nanmean(norm.reshape(len(norm),2,2,-1),axis=2).reshape(len(norm),-1)),('hh19',np.nanmean(norm[:,:2],axis=1)),('hh25',np.nanmean(norm[:,2:],axis=1))]:
 keep=np.nanstd(data[train],axis=0)>1e-6
 run(data[:,keep],'raw',label)
print('DONE',flush=True)
