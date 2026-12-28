"""Certify the reference association without truncating the candidate list.

The certificate uses the movie-derived reference observations and published
records only. Each ordered pair of distinct marks at each start is considered.
"""
from pathlib import Path
from functools import lru_cache
import json
import math
import sys

import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix, vstack
from scipy.spatial import cKDTree


@lru_cache(None)
def vectors(r2,initial):
    out=[]
    for x in range(8 if initial else 0,math.isqrt(r2)+1):
        y=math.isqrt(r2-x*x)
        if x*x+y*y==r2:
            out.append((x,y))
    assert out
    return np.asarray(out)


def positions(centers,flow,paths):
    xy=centers.copy()
    for _ in range(6):
        f=np.concatenate([xy[:1],xy[:-1]+flow])
        b=np.concatenate([xy[1:]-flow,xy[-1:]])
        w=1/(1+np.square(xy-centers).sum(2,keepdims=True)/2)
        xy=(w*centers+.3*(f+b)+.03*paths)/(w+.63)
    return xy


def competitive(xy,flow,records,bound):
    """Exclude higher-cost alternatives only by nonnegative lower bounds."""
    radius=math.sqrt(.4*math.expm1(bound))+1e-6
    k=len(records[0])
    edges=[]
    for t in range(len(xy)-k+1):
        a,b=cKDTree(xy[t]).query_pairs(96+radius,output_type='ndarray').T
        edges.append(np.stack([a,b,np.full_like(a,t)],1))
        edges.append(np.stack([b,a,np.full_like(a,t)],1))
    left,right,times=np.vstack(edges).T
    delta=xy[times,right]-xy[times,left]
    delta[:,1]=np.abs(delta[:,1])
    tree=cKDTree(delta)
    tables=[]
    for i,values in enumerate(records):
        assert values[0]<=96**2
        ids=tree.query_ball_point(vectors(values[0],True),radius)
        take=np.unique(np.concatenate(ids)).astype(int)
        u,v,s=left[take],right[take],times[take]
        cost=np.zeros(len(u))
        for j,value in enumerate(values):
            diff=xy[s+j,v]-xy[s+j,u]
            unsigned=np.abs(diff)
            if j==0:
                # In the first frame x must be positive, even for a reversed
                # hypothesis. Later both axes can have either sign.
                unsigned[:,0]=diff[:,0]
            vec=vectors(value,j==0)
            err=np.square(unsigned[:,None,:]-vec).sum(2)
            chosen=vec[np.argmin(err,axis=1)]*np.where(diff<0,-1,1)
            if j==0:
                chosen[:,0]=np.abs(chosen[:,0])
            cost+=np.log1p(np.square(diff-chosen).sum(1)/.4)
            if j:
                motion=flow[s+j-1,v]-flow[s+j-1,u]
                cost+=.5*np.log1p(np.square(chosen-last-motion).sum(1)/.8)
            good=cost<=bound
            cost,u,v,s,last=cost[good],u[good],v[good],s[good],chosen[good]
        tables.append((np.full(len(u),i),u,v,s,cost))
    return tuple(np.concatenate(col) for col in zip(*tables))


def certify(folder,records,limit=6.5,margin=.2):
    obs=folder/'reference'
    xy,flow,paths=[np.load(obs/(n+'.npy')) for n in ('centers','flow','paths')]
    picked=np.load(obs/'assignment.npy')
    n=len(picked)
    assert sorted(picked[:,:2].ravel())==list(range(2*n))
    bound=limit+margin+.0001
    i,a,b,t,cost=competitive(positions(xy,flow,paths),flow,records,bound)
    matches=(np.stack([a,b,t],1)==picked[i]).all(1)
    assert np.array_equal(i[matches],np.arange(n))
    best=cost[matches]
    # Check full agreement with every competitive entry in the solver's archive.
    short=np.load(obs/'hypotheses.npz')
    lookup={(int(r),int(u),int(v),int(s)):float(vv)
            for r,u,v,s,vv in zip(i,a,b,t,cost)}
    for r,j in zip(*np.where(short['cost']<bound-1e-8)):
        key=(r,short['left'][r,j],short['right'][r,j],short['start'][r,j])
        assert abs(lookup[key]-short['cost'][r,j])<1e-8
    del lookup

    # Each nonnegative mark price occurs once in any complete cover.
    # Capping all adjusted chosen costs makes the pruning bound rigorous.
    u,v=picked[:,:2].T
    ind=np.arange(n)
    cap=coo_matrix((np.ones(2*n),(np.tile(ind,2),np.r_[u,v])),shape=(n,2*n)).tocsr()
    used=np.zeros(len(i),bool)
    price=np.zeros(2*n)
    passes=0
    while True:
        selected=best+price[u]+price[v]
        gap=cost+price[a]+price[b]-selected[i]
        gap[matches]=np.inf
        if gap.min()>margin-1e-6:
            break
        used|=gap<margin-1e-6
        m=int(used.sum())
        alts=coo_matrix((np.ones(2*m),(np.tile(np.arange(m),2),np.r_[a[used],b[used]])),
                        shape=(m,2*n)).tocsr()
        constraints=vstack([cap,cap[i[used]]-alts])
        rhs=np.r_[limit-best,cost[used]-best[i[used]]-margin]
        result=linprog(np.ones(2*n),A_ub=constraints,b_ub=rhs,method='highs')
        assert result.success,result.message
        price=result.x
        passes+=1
        assert passes<=100
    assert price.min()>=-1e-9 and selected.max()<=limit+1e-7
    report=dict(all_ordered_hypotheses=n*(2*n)*(2*n-1)*(len(xy)-len(records[0])+1),
                cost_bound=bound,enumerated_below_bound=len(i),passes=passes,
                runner_up_bound=float(min(gap.min(),bound-selected.max())),
                max_selected_cost_with_prices=float(selected.max()),prices=price.tolist())
    print({k:v for k,v in report.items() if k!='prices'})
    (folder/'full_cover.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())


if __name__=='__main__':
    task=Path(__file__).resolve().parents[1]
    data=json.loads((task/'environment/assets/probes.json').read_bytes())
    certify(Path(sys.argv[1]),[p['squared_distances'] for p in data['pairs']])
