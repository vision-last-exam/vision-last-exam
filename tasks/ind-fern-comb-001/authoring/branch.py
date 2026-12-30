"""Mechanical spacing constraints on interleaving sprigs."""
import math
import numpy as np

def bow(a,b,q):
    x,y=a
    dx,dy=b[0]-x,b[1]-y
    d=math.hypot(dx,dy)
    return [(x+dx*t-4*t*(1-t)*q*dy/d, y+dy*t+4*t*(1-t)*q*dx/d)
            for t in (j/16 for j in range(17))]

def comb(rng):
    forks=[]
    for seam in range(1,8):
        row=5*seam
        hubs=[(x,row-.5) for x in (1.5,6.5,11.5,15.5,20.5,25.5)]
        while True:  # reject mechanically infeasible lots only
            parts=[[] for _ in hubs]
            count=[rng.randint(3,6) for _ in hubs]
            todo=list(range(len(hubs)))
            placed=[]
            for k in range(6):
                rng.shuffle(todo)
                for i in todo:
                    if k>=count[i]:
                        continue
                    a=hubs[i]
                    spots=[(x,y) for x in range(28)
                           for y in range(row-2,row+3)
                           if 1.36<math.dist((x,y),a)<6.4 and
                           (k>1 or (k==0)==(y<row)) and
                           all(math.dist((x,y),p)>1 for p in hubs)]
                    rng.shuffle(spots)
                    # Keep each finger well clear of columns, other fingers
                    # cut from its own level, and neighboring seam envelopes.
                    for b in spots:
                        if any(b==d for j,c,d,Z in placed): continue
                        d=math.dist(a,b)
                        qs=[.38,-.38,.73,-.73,1.03,-1.03]
                        rng.shuffle(qs)
                        for q in qs:
                            if abs(q)>.32*d: continue
                            curve=bow(a,b,q)
                            if min(y for x,y in curve)<row-2.13 or max(y for x,y in curve)>row+2.13: continue
                            T=np.asarray(curve)
                            if any(min(math.dist(h,p) for p in curve)<.58 for h in hubs if h!=a): continue
                            ok=True
                            for j,c,e,Z in placed:
                                if np.min(np.sum((T-e)**2,axis=1))<.445**2 or np.min(np.sum((Z-b)**2,axis=1))<.445**2:
                                    ok=False
                                    break
                                if i%2==j%2:
                                    if i==j:
                                        # Shared collar is intentional.
                                        if math.dist(curve[3],Z[3])<.33:
                                            ok=False
                                            break
                                    elif np.min(np.sum((T[:,None,:]-Z)**2,axis=2))<.42**2:
                                        ok=False
                                        break
                            if ok:
                                placed.append((i,a,b,T))
                                parts[i].append((*b,q))
                                break
                        else:
                            continue
                        break
            if all(len(p)==n for p,n in zip(parts,count)):
                break
        forks.extend([[x,y,sorted(p)] for (x,y),p in zip(hubs,parts)])
    return forks
