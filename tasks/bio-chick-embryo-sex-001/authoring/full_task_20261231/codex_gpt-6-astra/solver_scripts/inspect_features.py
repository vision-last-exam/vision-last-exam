import numpy as np
from scipy.stats import ttest_ind
from sklearn.metrics import roc_auc_score
z=np.load('egg_features.npz'); X=z['X']; y=z['y']; names=z['names']; groups=z['groups']
tr=y>=0
for k,block in enumerate(['HH19 heart','HH19 wide','HH25 heart','HH25 wide']):
 a=X[tr,k];yy=y[tr]
 t,p=ttest_ind(a[yy==1],a[yy==0],axis=0,nan_policy='omit',equal_var=False)
 print('\n',block)
 order=np.argsort(p)
 for j in order[:12]:
  diff=[]
  for i in range(1,6):
   mu_a=np.nanmean(X[groups==f'pair_{i}/A',k,j]);mu_b=np.nanmean(X[groups==f'pair_{i}/B',k,j])
   diff.append(round(float((mu_a-mu_b)/(np.nanstd(a[:,j])+1e-9)*np.sign(t[j])),3))
  good=np.isfinite(a[:,j]);auc=roc_auc_score(yy[good],a[good,j]*np.sign(t[j]))
  print(names[j], 't',round(t[j],3),'auc',round(auc,3),'diff',diff)
