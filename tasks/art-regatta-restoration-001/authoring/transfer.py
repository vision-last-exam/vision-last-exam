"""Measure diagnostic performance, with privileged layout truth only for evaluation."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
import numpy as np
import json
import sys
from inspect_film import measure,register,crops
book=json.load(open(sys.argv[1]))
truth=np.array([[(val,q['first_half']*(-1)**i) for i,val in enumerate(q['strokes'])] for q in book['carriers']])
print('estimated throws from film')
film=sys.argv[2]
for jitter,ofs in [((0,0),(6,7,8)),((-10,10),(6,7,8)),((10,-10),(6,7,8)),((0,0),(5,6,7))]:
    s=measure(film,ofs,jitter)
    r=register(s)
    from inspect_film import candidates,TURNS
    raw=np.array(TURNS)[s.mean((2,3)).argmax(-1)]
    c,alljoint=candidates(s)
    print('global gap',np.diff(np.sort(alljoint),axis=-1)[:,-1].round(4),'single exact',np.sum((raw==truth).all(2)))
    gaps=np.diff(np.sort(s.mean((2,3)),axis=-1),axis=-1)[:,:,-1]
    print(jitter,ofs,'gap min',gaps.min(),'exact',np.sum((r==truth).all(axis=2)))
    if not (r==truth).all():
        print('errs',[(i,j,r[i,j],truth[i,j]) for i,j in zip(*np.where((r!=truth).any(axis=2)))])
    if jitter==(0,0) and ofs==(6,7,8):
        print('first end',np.sum((register(s[:,:,:1])==truth).all(axis=2)), 'second',np.sum((register(s[:,:,1:])==truth).all(axis=2)))
        print('min peak',s.mean((2,3)).max(axis=-1).min())
        print('uniform drive',np.sum((abs(r[:,:,0])==4)))
        print(r)
        if len(sys.argv)>3: crops(film,r,sys.argv[3])
