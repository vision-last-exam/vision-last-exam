"""Cable harness fabrication. Run after drop.py and before optical simulation."""
import numpy as np
from pathlib import Path
import sys
from drop import *
from radiator import pointer,lib


def jig():
    t=np.arange(H+1)/H
    return t,t*t*(3-2*t),16*(t-t*t)**2


def xs(i):
    return M+(i+.5)*P


def fabric(rng,ranks):
    t,S,B=jig()
    n=np.arange(Q)
    a=xs(n)
    delta=xs(ranks)-a
    b=rng.uniform(-69,69,Q)
    c=rng.uniform(-3.5,3.5,Q)
    for i in range(Q):
        if min(i,ranks[i])<4:
            b[i]=51+0.25*abs(b[i])
        if max(i,ranks[i])>=Q-4:
            b[i]=-51-0.25*abs(b[i])
    harmonic=np.sin(t[None,:]*rng.uniform(8,25,(Q,1))+rng.uniform(0,6.3,(Q,1)))
    x=(a[:,None]+delta[:,None]*S+B*(b[:,None]+
        c[:,None]*3*(2*t-1)+harmonic*1.8))
    depth=np.zeros(Q)
    order=rng.permutation(Q)
    rolls=rng.uniform(-175,175,(Q,400))
    tmp=x[order].copy()
    e=lib.clearances(Q,H+1,rolls.shape[1],*[pointer(u) for u in (tmp,B,rolls,depth)])
    assert e<0, ('collision',e)
    z=depth[np.argsort(order),None]*B
    return np.stack([x,z],axis=-1)


def make(seed,outfile):
    rng=np.random.default_rng([int(seed),13])
    runs=structure(seed)[-1]
    curves=np.stack([[fabric(rng,r) for r in row] for row in runs])
    print('range',curves.reshape(-1,2).min(0),curves.reshape(-1,2).max(0),
          'peak slope',np.linalg.norm(np.diff(curves,axis=3),axis=-1).max())
    with Path(outfile).open('xb') as f:
        np.save(f,curves)

if __name__=='__main__':
    make(int(sys.argv[1]),sys.argv[2])
