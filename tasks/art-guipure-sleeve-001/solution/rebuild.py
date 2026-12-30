"""Offline image-to-route reconstruction."""
import sys,json
from pathlib import Path
from collections import Counter
import numpy as np
import sight,cuff

def evidence(log,selector=lambda z:z):
    centers=[]
    pp=[]
    for core,edges in log:
        centers.append(int(np.argmax(core))+1)
        for d,views in edges:
            if not views:
                pp.append(None)
                continue
            vals=[x for row in selector(views) for x in row if x!=-1]
            pp.append(list(Counter(vals)))
    return pp,centers

def infer(log):
    e,centers=evidence(log)
    valid=cuff.matches(cuff.mate_matrix(sight.pairs),e)
    hem=np.array([k is None for k in e])
    # Minimize missing visual joins, with at most two erased seams.
    plans,n=cuff.solve(valid,hem)
    if not plans:
        plans,n=cuff.solve(valid,hem,relax=1)
    if not plans:
        plans,n=cuff.solve(valid,hem,relax=2)
    answers=[cuff.cord(p,centers) for p in plans]
    assert len(plans)==1,"No unambiguous repair"
    return answers[0]

if __name__=='__main__':
    root=Path(sys.argv[1])
    log=sight.read(root/'drum.mp4')
    (root/'answer.json').write_text(json.dumps(infer(log))+'\n')
