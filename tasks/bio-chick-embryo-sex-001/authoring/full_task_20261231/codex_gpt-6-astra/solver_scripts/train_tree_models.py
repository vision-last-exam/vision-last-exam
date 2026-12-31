import os,time,csv,json,warnings
os.environ.setdefault('OMP_NUM_THREADS','2')
import numpy as np
from sklearn.model_selection import StratifiedKFold
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression, RidgeClassifier
from sklearn.svm import SVC
from sklearn.ensemble import ExtraTreesClassifier,HistGradientBoostingClassifier,RandomForestClassifier
from sklearn.feature_selection import SelectKBest, f_classif, VarianceThreshold
from sklearn.metrics import roc_auc_score, accuracy_score
warnings.filterwarnings('ignore')

if __name__=='__main__':
 d=np.load('image_features.npz'); x=d['X']; names=d['names']
 meta=json.load(open('metadata.json'))
 ids=sorted(set(m['egg'] for m in meta));index={v:i for i,v in enumerate(ids)}
 y=np.array([next(m['label'] for m in meta if m['egg']==egg) for egg in ids]); groups=np.array([next(m['group'] for m in meta if m['egg']==egg) for egg in ids])
 blocks=[(s,v) for s in ['HH19','HH25'] for v in ['heart','wide']]
 X=np.full((len(ids),len(blocks),x.shape[1]),np.nan,dtype=np.float32)
 for i,e in enumerate(ids):
  for j,(s,v) in enumerate(blocks):
   rows=[k for k,m in enumerate(meta) if m['egg']==e and m['stage']==s and m['view']==v]
   if rows:X[i,j]=np.nanmean(x[rows],axis=0)
 np.savez_compressed('egg_features.npz',X=X,y=y,ids=np.array(ids),groups=groups,names=names)
 train=y>=0;test=~train
 folds=list(StratifiedKFold(5,shuffle=True,random_state=812).split(X[train],y[train]))
 results={}
 def run(name,data,model):
  t=time.time(); z=data[train]; q=data[test];yt=y[train];oof=np.zeros(len(z));pred=[]
  for tr,va in folds:
   model.fit(z[tr],yt[tr]);oof[va]=model.predict_proba(z[va])[:,1];pred.append(model.predict_proba(q)[:,1])
  pred=np.mean(pred,axis=0)
  auc=roc_auc_score(yt,oof);acc=accuracy_score(yt,oof>.5)
  diffs={f'pair_{i}':float(pred[groups[test]==f'pair_{i}/A'].mean()-pred[groups[test]==f'pair_{i}/B'].mean()) for i in range(1,6)}
  print(name,'auc',round(auc,4),'acc',round(acc,4),'A-B', {k:round(v,4) for k,v in diffs.items()},'sec',round(time.time()-t,1),flush=True)
  results[name]=dict(auc=auc,acc=acc,diffs=diffs,oof=oof.tolist(),pred=pred.tolist())
  json.dump(dict(results=results,train_ids=np.array(ids)[train].tolist(),query_ids=np.array(ids)[test].tolist(),query_groups=groups[test].tolist()),open('tree_results.json','w'))
 flat=X.reshape(len(X),-1)
 for c in []:
  run(f'logistic_all_C{c}',flat,make_pipeline(SimpleImputer(add_indicator=True),StandardScaler(),LogisticRegression(C=c,max_iter=3000,solver='liblinear')))
 for c in []:
  run(f'svm_all_C{c}',flat,make_pipeline(SimpleImputer(add_indicator=True),StandardScaler(),SVC(C=c,probability=True,random_state=231)))
 run('extra_trees',flat,make_pipeline(SimpleImputer(add_indicator=True),ExtraTreesClassifier(n_estimators=300,min_samples_leaf=8,max_features=.1,n_jobs=8,random_state=31)))
 run('hist_gb',flat,make_pipeline(SimpleImputer(add_indicator=True),VarianceThreshold(1e-8),SelectKBest(f_classif,k=300),HistGradientBoostingClassifier(max_iter=250,max_leaf_nodes=7,l2_regularization=10,learning_rate=.04,random_state=31)))
 for j,b in enumerate(blocks):
  for c in [.001,.01]:
   run(f'logistic_{b[0]}_{b[1]}_C{c}',X[:,j],make_pipeline(SimpleImputer(add_indicator=True),StandardScaler(),LogisticRegression(C=c,max_iter=2000,solver='liblinear')))
 print('DONE',flush=True)
