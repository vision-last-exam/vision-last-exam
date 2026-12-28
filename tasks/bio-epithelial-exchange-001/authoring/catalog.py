"""Build the two unlinked tables and prove a unique cover of the source tracks."""
import json
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from collections import defaultdict,Counter

def exact_cover(pos,records):
    """Enumerate all allowed triples of two tracks and a start, then propagate."""
    k=len(records[0]['squared_distances'])
    lookup=defaultdict(list)
    for j,r in enumerate(records):
        lookup[tuple(r['squared_distances'])].append(j)
    first=[row[0] for row in lookup]
    pool=[[] for r in records]
    total=0
    for s in range(len(pos)-k+1):
        u,v=cKDTree(pos[s]).query_pairs(96,output_type='ndarray').T
        dx=pos[s,v,0]-pos[s,u,0]
        a,b=np.where(dx>0,u,v),np.where(dx>0,v,u)
        keep=np.abs(dx)>=8
        a,b=a[keep],b[keep]
        total+=len(a)
        d=np.square(pos[s:s+k,a]-pos[s:s+k,b]).sum(2).T
        for m in np.flatnonzero(np.isin(d[:,0],first)):
            for j in lookup.get(tuple(d[m]),[]):
                pool[j].append((int(a[m]),int(b[m]),s))
    print('Admissible pairs and start frames',total)
    print('Number of exact local matches',dict(Counter(map(len,pool))))
    rows={}
    picked=set()
    turns=[]
    while len(rows)<len(pool):
        forced={}
        for j,items in enumerate(pool):
            if j in rows:continue
            valid=[u for u in items if not (set(u[:2])&picked)]
            assert valid,'Invalid exact cover'
            if len(valid)==1:forced[j]=valid[0]
        if not forced:raise ValueError('Cannot certify by elimination')
        for j,u in forced.items():
            assert not picked&set(u[:2])
            picked.update(u[:2])
            rows[j]=u
        turns.append(len(forced))
    assert picked==set(range(pos.shape[1]))
    print('Unique assignment, forced records per pass',turns)
    return rows,pool


def make_index(maps,core,all_groups):
    folder=Path(__file__).parent
    meta=json.loads((folder/'records.json').read_bytes())
    ids=json.loads((folder/'pair_ids.json').read_bytes())
    names={i:name for name,(i,s,t,j) in meta.items()}
    assert set.union(*all_groups)<=set(names)<=core
    assert sorted(n for pair in ids for n in pair)==sorted(meta)
    points=[None]*len(meta)
    raw=[None]*len(meta)
    dates={}
    for name,(i,s,t,j) in meta.items():
        assert points[j] is None
        points[j]=[t,*maps[t][1][i]]
        raw[j]=i
        dates[name]=s
    pos=np.array([[m[1][i] for i in raw] for m in maps])
    expected={}
    records=[]
    k=3
    for j,(left,right) in enumerate(ids):
        a,b=meta[left][3],meta[right][3]
        s=dates[left]
        assert 0<=s<=32-k and s==dates[right]
        delta=pos[s:s+k,b]-pos[s:s+k,a]
        dist=np.square(delta).sum(1)
        assert delta[0,0]>=8 and dist[0]<=96**2
        expected[j]=(a,b,s)
        records.append(dict(ids=[left,right],squared_distances=dist.tolist()))
    assert exact_cover(pos,records)[0]==expected
    return names,records,dates,points
