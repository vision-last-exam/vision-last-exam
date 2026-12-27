# Trained CoastCam comparators on variant C queries, saved official test probs.
import sys, os, json, glob, numpy as np, pandas as pd
sys.path.insert(0,'/home/hshen14/claude_outbox/2026-12-27_coastcam_vle_variant_c/code')
from score_c import score,L
OUT='/home/hshen14/claude_outbox/2026-12-27_coastcam_vle_variant_c'; Q=pd.read_csv('/tmp/hshen14_vle_coastcam/variant_c/queries_key.csv')
md=pd.read_csv('/tmp/hshen14_vle_coastcam/metadata_all.csv'); md['row_in_split']=md.groupby('split').cumcount(); te=md[md.split=='test'].reset_index(drop=True)
assert all(te.image[Q.row_in_split].values==Q.image.values); key={r.item_id:r.cls for _,r in Q.iterrows()}
R='/home/hshen14/seastate_weights/_coastcam_runs_20261114/bench'; fams={}
for d in sorted(glob.glob(R+'/*_s[0-9]')): fams.setdefault(os.path.basename(d).rsplit('_s',1)[0],[]).append(d)
res={}; preds={}; famsum={}
for fam,ds in fams.items():
 arr=[]
 for d in sorted(ds):
  nm=os.path.basename(d); p=np.load(d+'/probs_test_wmo.npy'); assert p.shape==(len(te),6)
  pq=p[Q.row_in_split.values,1:4].astype(float)  # only allowed target classes WMO2,3,4
  arr.append(pq); ans={q:L[int(np.argmax(row))] for q,row in zip(Q.item_id,pq)}; preds[nm]=ans; res[nm]=score(ans,key)
 pm=np.mean(arr,0); ans={q:L[int(np.argmax(row))] for q,row in zip(Q.item_id,pm)}; preds[fam+'_ens3']=ans; res[fam+'_ens3']=score(ans,key)
 famsum[fam]=[res[os.path.basename(d)]['accuracy'] for d in sorted(ds)]
rng=np.random.default_rng(20261227); B=20000; accs=[]; macros=[]; passes=0
for b in range(B):
 ans={q:L[int(k)] for q,k in zip(Q.item_id,rng.integers(0,3,len(Q)))}; m=score(ans,key); accs.append(m['accuracy']); macros.append(m['macro_recall']); passes+=m['binary_pass']
for c in L: res['constant_'+c]=score({q:c for q in Q.item_id},key)
json.dump({'metrics':res,'predictions':preds,'family_seed_acc':famsum,'random':{'B':B,'mean_accuracy':float(np.mean(accs)),'mean_macro_recall':float(np.mean(macros)),'empirical_pass_rate':passes/B},'primary':'deit3_small_ens3','query_n':len(Q)},open(OUT+'/baselines_c.json','w'),indent=2)
print('random', {'B':B,'mean_acc':float(np.mean(accs)),'mean_macro':float(np.mean(macros)),'pass':passes/B})
for k in ['deit3_small_ens3','deit3_base_ens3']+[f'{f}_s{s}' for f in ['deit3_small'] for s in range(3)]+['constant_SMOOTH']:
 v=res[k]; print(k,'acc',round(v['accuracy'],3),'macro',round(v['macro_recall'],3),'per',{c:round(x,3) for c,x in v['per_class_recall'].items()},'ge2',v['errors_ge2_steps'],'pass',v['binary_pass'])
print('family seed acc ranges',{f:(min(x),max(x)) for f,x in famsum.items()})
