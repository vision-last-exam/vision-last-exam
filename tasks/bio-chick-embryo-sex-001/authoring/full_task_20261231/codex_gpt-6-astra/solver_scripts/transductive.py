import os,json,sys,time,warnings,itertools,argparse
import numpy as np
from scipy.linalg import eigh,solve
from sklearn.preprocessing import StandardScaler
from sklearn.impute import SimpleImputer
from sklearn.metrics import roc_auc_score
warnings.filterwarnings('ignore')
p=argparse.ArgumentParser();p.add_argument('--file',default='egg_normalized.npz');p.add_argument('--mode',default='pooled');p.add_argument('--repeats',type=int,default=12);p.add_argument('--out',default='transductive_results.json');a=p.parse_args()
z=np.load(a.file);X=z['X'].astype(float);y=z['y'];ids=z['ids'];groups=z['groups'];trids=np.flatnonzero(y>=0);qids=np.flatnonzero(y<0)
if a.mode=='pooled':
 mu=np.nanmean(X[trids],axis=0);sd=np.maximum(np.nanstd(X[trids],axis=0),1e-5);X=np.nanmean(np.clip((X-mu)/sd,-10,10),axis=1)
else:X=X.reshape(len(X),-1)
if a.mode=='log':
 scale=np.maximum(np.nanmedian(np.abs(X[trids]),axis=0),np.nanstd(X[trids],axis=0)*.05);scale=np.maximum(scale,1e-5);X=np.arcsinh(X/scale)
X=X[:,np.nanstd(X[trids],axis=0)>1e-6]
S=np.array(list(itertools.product([-1.,1.],repeat=5)))
alphas=[.03,.1,.3,1,3,10];strengths=[0,.03,.1,.3,1,3]
records=[];start=time.time();rng=np.random.default_rng(314)
for run in range(a.repeats+1):
 if run<a.repeats:
  pos=rng.permutation(trids[y[trids]==1])[:150];neg=rng.permutation(trids[y[trids]==0])[:150]
  va=np.ravel(np.array([[pos[i*30:(i+1)*30],neg[i*30:(i+1)*30]] for i in range(5)]));tr=np.setdiff1d(trids,va)
  D=np.zeros((300,5))
  for i in range(5):D[i*60:i*60+30,i]=1;D[i*60+30:(i+1)*60,i]=-1
 else:
  tr=trids;va=qids;D=np.column_stack([(groups[va]==f'pair_{i}/A').astype(float)-(groups[va]==f'pair_{i}/B').astype(float) for i in range(1,6)])
 imp=SimpleImputer().fit(X[tr]);xx=imp.transform(X);sc=StandardScaler().fit(xx[tr]);xx=np.clip(sc.transform(xx),-10,10);t=xx[tr];v=xx[va];n=t.shape[1]
 K=t@t.T/n+1;V=v@t.T/n+1;Q=v@v.T/n+1
 ev,U=eigh(K,check_finite=False);ev=np.maximum(ev,0);vU=V@U;c=U.T@(y[tr]*2-1)
 output={}
 for alpha in alphas:
  mean=vU@(c/(ev+alpha))
  residual=(Q-(vU/(ev+alpha))@vU.T)/alpha
  residual=(residual+residual.T)/2
  er,ur=eigh(residual,check_finite=False);er=np.maximum(er,0);dd=ur.T@D;mm=ur.T@mean
  for strength in strengths:
   inv=1/(1+strength*er);b=dd.T@(inv*mm);H=(dd.T*inv)@dd
   score=S@b-.5*np.einsum('ij,jk,ik->i',S,H,S)
   pred=S[np.argmax(score)]; key=f'{alpha}_{strength}'
   score-=score.max();probs=np.exp(score);probs/=probs.sum();marg=(probs[:,None]*(S==1)).sum(0)
   output[key]=dict(pred=pred.tolist(),marginal=marg.tolist(),score=score.tolist())
 records.append(output)
 if run<a.repeats:
  rank=[]
  for key in output:
   corr=np.array([np.array(r[key]['pred'])==1 for r in records]);rank.append((corr.mean(),np.all(corr,axis=1).mean(),key))
  rank=sorted(rank,reverse=True)
  print('run',run,'best',rank[:5],'seconds',round(time.time()-start,1),flush=True)
 else:
  rank=[]
  for key in output:
   corr=np.array([np.array(r[key]['pred'])==1 for r in records[:-1]]);rank.append((corr.mean(),np.all(corr,axis=1).mean(),key))
  rank=sorted(rank,reverse=True)
  for acc,allacc,key in rank[:15]:print('FINAL',key,round(acc,3),round(allacc,3),'female', ['A' if s==1 else 'B' for s in output[key]['pred']],'marginal',np.round(output[key]['marginal'],3),flush=True)
 json.dump(dict(file=a.file,mode=a.mode,records=records,signs=S.tolist()),open(a.out,'w'))
