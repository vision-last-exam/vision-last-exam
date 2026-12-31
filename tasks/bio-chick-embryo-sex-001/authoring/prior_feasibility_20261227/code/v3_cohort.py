"""PREREG A1.2: cohort-pair design. From saved V2 query scores, P(all 5 pairs correct) by 20,000 random disjoint cohort assignments."""
import json, glob, numpy as np, sys
ROOT='/home/hshen14/claude_outbox/2026-12-27_sexing_vle_feasibility'
def p_all(sc, yq, m, R=20000, seed=0):
    rng=np.random.default_rng(seed); sc=np.asarray(sc); yq=np.asarray(yq)
    F=np.where(yq==1)[0]; M=np.where(yq==0)[0]; ok=0; pair_ok=0
    for _ in range(R):
        f=rng.permutation(F)[:5*m].reshape(5,m); mm=rng.permutation(M)[:5*m].reshape(5,m)
        c=sc[f].mean(1)>sc[mm].mean(1); ok+=c.all(); pair_ok+=c.sum()
    return ok/R, pair_ok/(5*R)
out={}
for f in sorted(glob.glob(f'{ROOT}/analysis/v2/draw?_nq150.json')):
    d=json.load(open(f)); yq=d['R']['query_y']; r={}
    for name,sc in [('R',d['R']['scores']),('shortcut_a',d['shortcut_a_rawstats']['scores']),('shortcut_b',d['shortcut_b_png8stats']['scores']),('meta',d['meta_not_exposed']['scores'])]:
        for m in (15,30):
            pa,pp=p_all(sc,yq,m); r[f'{name}_m{m}']={'p_all5':round(pa,4),'p_pair':round(pp,4)}
    out[f'draw{d["draw"]}']=r; print(d['draw'], json.dumps(r), flush=True)
passes=sum(v['R_m30']['p_all5']>=0.9 for v in out.values())
sc_ok=all(v[f'{s}_m30']['p_all5']<0.2 for v in out.values() for s in ('shortcut_a','shortcut_b'))
out['decision']={'draws_R_pass':int(passes),'n_draws':len(out),'shortcuts_fail':sc_ok,'V3_PASS':bool(passes>=4 and sc_ok)}
print(out['decision']); json.dump(out,open(f'{ROOT}/analysis/v3_cohort.json','w'),indent=1)
