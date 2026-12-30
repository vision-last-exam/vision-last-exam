"""Post hoc audit on a generated case. Never used by the solution."""
from pathlib import Path
from collections import Counter
import sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
import rebuild, cuff, sight
import cv2
cv2.setNumThreads(1)
table=cuff.mate_matrix(sight.pairs)
def ground(job):
    ix={tuple(map(tuple,p)):i for i,p in enumerate(sight.pairs)}
    e=[]
    mates={}
    ports={}
    for k,u in enumerate(job['units']):
        for a,z in enumerate(u['sides']):
            ports[u['original'],(a+u['north'])%4]=4*k+a
            e.append(None if z is None else ix[tuple(sorted(tuple(sorted(g)) for g in z))])
    for i in range(96):
        for dir,j in [(1,(i//12)*12+(i+1)%12),(2,i+12)]:
            if j>=96:continue
            s,t=ports[i,dir],ports[j,(dir+2)%4]
            mates[s],mates[t]=t,s
    return e,mates
def joins(p):
    for i,x in enumerate(p):
        for a,j in [(1,i//12*12+(i+1)%12),(2,i+12)]:
            if j<96:
                y=p[j]
                yield (x//4)*4+(x+a)%4, (y//4)*4+(y+a+2)%4

def audit(root):
    job=json.loads((root/'fabric.json').read_text())
    gt=json.loads((root/'gt.json').read_text())
    e,mates=ground(job)
    z=json.loads((root/'log.json').read_text())
    margins=[sorted(c)[-1]-sorted(c)[-2] for c,_ in z]
    print('minimum core margin',min(margins))
    density=np.array([d for _,es in z for d,_ in es])
    hemi=density<.25
    print('hem max',max(density[hemi]),'lace min',min(density[~hemi]))
    print('correct core readings',sum(1+np.argmax(v)==u['center'] for (v,_),u in zip(z,job['units'])))
    assert np.array_equal(hemi,[v is None for v in e])
    for name,select in [
        ('one-mask',lambda v:[v[0][2:3]]),
        ('centre',lambda v:v[:1]),
        ('side',lambda v:v[1:]),
        ('evens',lambda v:[w[::2] for w in v]),
        ('odds',lambda v:[w[1::2] for w in v]),
        ('all',lambda v:v)]:
        pp,centers=rebuild.evidence(z,select)
        h=Counter(len(t) for t in pp if t is not None)
        misses=[i for i,t in enumerate(pp) if t is not None and e[i] not in t]
        ok=cuff.matches(table,pp)
        ans,n=cuff.solve(ok,hemi)
        print(name,sorted(h.items()),'miss',len(misses),misses[:6],'viable directed mates',int(ok.sum()),'assemblies',len(ans),'nodes',n)
    print('unique across single-seam erasures',len(cuff.solve(ok,hemi,relax=1)[0]))
    near,n=cuff.solve(ok,hemi,relax=2)
    print('two-seam erasures up to second distinct layout',len(near),n)
    for p in near:
        diff=[(a,b) for a,b in joins(p) if not ok[a,b]]
        print('invalid observed joins',diff,'answer matches',gt==cuff.cord(p,centers))
    plans,n=cuff.solve(cuff.matches(table,[None if k is None else [k] for k in e]),hemi)
    assert len(plans)==1 and gt==cuff.cord(plans[0],centers)
    print('retaining spurious visual pairings preserves layout',ans==plans)
    print('all latent seams accepted by image relation',all(ok[i,j] for i,j in mates.items()))
    print('ablate centre only, distinct results changing one panel',
          len({str(cuff.cord(plans[0],centers[:i]+[q]+centers[i+1:]))
               for i in range(96) for q in [1,2,3]})-1)
    changes=[]
    for i in range(96):
        if hemi[4*i:4*i+4].any():continue
        p=plans[0].copy()
        j=next(k for k,u in enumerate(p) if u//4==i)
        p[j]=4*i+(p[j]+1)%4
        changes.append(str(cuff.cord(p,centers)))
    print('ablate all arches, distinct results under individual inner turns',len(set(changes+[str(gt)]))-1)
    print('most ambiguous sectors')
    for count,s in sorted(((len(t),i) for i,t in enumerate(pp) if t),reverse=True)[:4]:
        t=mates[s]
        print(s,t,e[s],e[t],pp[s],pp[t])
    # Direct mirror-appearance matching baseline, allowing every other panel.
    idx=sorted(mates)
    frames=[views[0] for views in sight.scan(root/'drum.mp4')]
    crops=np.array([cv2.resize(np.rot90(frames[s//4],s%4)[77:245,104:616,1],(96,32),interpolation=cv2.INTER_AREA) for s in idx])
    crops-=np.mean(crops,(1,2),keepdims=True)
    crops/=np.sqrt((crops*crops).sum((1,2),keepdims=True))
    sim=crops.reshape(360,-1)@crops[:,:,::-1].reshape(360,-1).T
    sim[np.equal.outer(np.array(idx)//4,np.array(idx)//4)]=-np.inf
    rank=[1+int((v>v[idx.index(mates[i])]).sum()) for i,v in zip(idx,sim)]
    print('NCC top1, top10, median rank',rank.count(1),sum(v<=10 for v in rank),np.median(rank))
if __name__=='__main__':
    for root in sys.argv[1:]:
        print(root)
        audit(Path(root))
