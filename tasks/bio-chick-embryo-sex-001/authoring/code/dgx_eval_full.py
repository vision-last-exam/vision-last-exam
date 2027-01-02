"""Evaluate full-data both-day GoogLeNet member scores (out_full) on frozen V2 draws + V3 cohort design."""
import os, sys, json, glob, numpy as np
from scipy.stats import rankdata
B='/home/antares/sexing_vle_sprint'; D=B+'/out_full'
def auc(y,p):
    y=np.asarray(y); p=np.asarray(p); r=rankdata(p); n1=(y==1).sum(); n0=len(y)-n1
    return float((r[y==1].sum()-n1*(n1+1)/2)/(n1*n0))
def p_all(sc,yq,m=30,R=20000,seed=0):
    rng=np.random.default_rng(seed); sc=np.asarray(sc); yq=np.asarray(yq); F=np.where(yq==1)[0]; M=np.where(yq==0)[0]
    ok=0; pair=0
    for _ in range(R):
        f=rng.permutation(F)[:5*m].reshape(5,m); mm=rng.permutation(M)[:5*m].reshape(5,m)
        c=sc[f].mean(1)>sc[mm].mean(1); ok+=int(c.all()); pair+=int(c.sum())
    return ok/R, pair/(5*R)
def ens(d, members):
    zs=[]; 
    for m in members:
        f=f'{D}/{m}_d{d}.npz'
        if not os.path.exists(f): return None
        zs.append(np.load(f))
    qe=zs[0]['qeggs']; y=zs[0]['qy']
    assert all(np.array_equal(z['qeggs'],qe) for z in zs)
    s_all=np.mean([z['s_all'] for z in zs],axis=0); s_19=np.mean([z['s_19'] for z in zs],axis=0)
    return qe,y,s_all,s_19
if __name__=='__main__':
    members=sys.argv[1].split(',') if len(sys.argv)>1 else ['wide_s0','heart_s0','wide_s1','heart_s1']
    out={'members':members,'draws':{}}
    for d in range(5):
        r=ens(d,members)
        if r is None: continue
        qe,y,s_all,s_19=r
        a1=int(((s_all>0).astype(int)==y).sum()); a2=int(((s_19>0).astype(int)==y).sum())
        pb=p_all(s_all,y,30); ph=p_all(s_19,y,30)
        row=dict(acc_bothdays=a1/300,correct_bothdays=a1,auc_bothdays=auc(y,s_all),acc_hh19=a2/300,correct_hh19=a2,auc_hh19=auc(y,s_19),
                 p_all5_m30_bothdays=pb[0],p_pair_m30_bothdays=pb[1],p_all5_m30_hh19=ph[0],p_pair_m30_hh19=ph[1])
        print('draw',d,{k:(round(v,4) if isinstance(v,float) else v) for k,v in row.items()},flush=True)
        out['draws'][d]=row
    # actual draw2 cohort item
    if 2 in out['draws']:
        qe,y,s_all,s_19=ens(2,members)
        sc=dict(zip(qe.tolist(),s_all.tolist()))
        coh=json.load(open(B+'/cohorts_draw2.json')); pairs=[]
        for p in coh['pairs']:
            A=float(np.mean([sc[int(e)] for e in p['A']])); Bv=float(np.mean([sc[int(e)] for e in p['B']]))
            pred='A' if A>Bv else 'B'; pairs.append(dict(pair=p['pair'],A_mean=A,B_mean=Bv,pred=pred,truth=p['female'],correct=pred==p['female'],margin=abs(A-Bv)))
        res=dict(correct=sum(p['correct'] for p in pairs),pairs=pairs,all5=all(p['correct'] for p in pairs))
        out['actual_draw2']=res; print('ACTUAL',json.dumps(res),flush=True)
    json.dump(out,open(D+'/ensemble_eval.json','w'),indent=1)
