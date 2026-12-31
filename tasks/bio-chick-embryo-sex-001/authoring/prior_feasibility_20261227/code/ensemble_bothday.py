import glob, json, os
import numpy as np
from sklearn.metrics import roc_auc_score
D='/home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility/analysis/gnet_bothday'
lg=lambda p: np.log(np.clip(p,1e-4,1-1e-4)/np.clip(1-p,1e-4,1-1e-4))
def have(m,d): return os.path.exists(f'{D}/{m}_d{d}.npz')
ordered=['wide_s0','heart_s0','wide_s1','heart_s1','wide_s2','heart_s2','wide_s3','heart_s3']
sets=[]
for k in range(1,9):
    cand=ordered[:k]
    if all(have(m,d) for m in cand for d in range(5)): sets.append(cand)
for v in ['wide','heart']:
    for seeds in [[0],[1],[2],[3],[0,1],[1,2],[0,1,2],[0,1,2,3]]:
        cand=[f'{v}_s{s}' for s in seeds]
        if all(have(m,d) for m in cand for d in range(5)): sets.append(cand)
out={}
for mem in sets:
    names='+'.join(mem); rows=[]
    for d in range(5):
        zs=[np.load(f'{D}/{m}_d{d}.npz') for m in mem]
        y=zs[0]['qy']; p=np.mean([z['p19'] for z in zs],axis=0)
        acc=int(((p>0.5).astype(int)==y).sum()); auc=float(roc_auc_score(y,p))
        sbs=[]
        for z in zs:
            p19=z['p19']; p25=z['p25']; has=~np.isnan(p25)
            s=lg(p19).copy(); s[has]=(lg(p19[has])+lg(p25[has]))/2
            sbs.append(s)
        s=np.mean(sbs,axis=0); accb=int(((s>0).astype(int)==y).sum()); aucb=float(roc_auc_score(y,s))
        rows.append(dict(draw=d,correct_hh19=acc,acc_hh19=acc/300,auc_hh19=auc,pass_hh19=bool(acc>=171),
                         correct_bothdays=accb,acc_bothdays=accb/300,auc_bothdays=aucb))
    accs=np.array([r['correct_hh19'] for r in rows]); out[names]=dict(rows=rows,mean_correct=float(accs.mean()),passes=int(sum(accs>=171)),
        mean_acc=float(accs.mean()/300),mean_auc=float(np.mean([r['auc_hh19'] for r in rows])),
        mean_bothdays_correct=float(np.mean([r['correct_bothdays'] for r in rows])),
        mean_bothdays_acc=float(np.mean([r['correct_bothdays'] for r in rows])/300),
        mean_auc_bothdays=float(np.mean([r['auc_bothdays'] for r in rows])))
    print(names, 'HH19', [r['correct_hh19'] for r in rows], 'mean', round(accs.mean(),1), 'pass', int(sum(accs>=171)), 'AUC', round(out[names]['mean_auc'],3), '| bothdays', [r['correct_bothdays'] for r in rows], 'mean', round(out[names]['mean_bothdays_correct'],1), 'AUC', round(out[names]['mean_auc_bothdays'],3))
json.dump(out,open(f'{D}/ensemble_summary.json','w'),indent=1)
print('saved', f'{D}/ensemble_summary.json')
