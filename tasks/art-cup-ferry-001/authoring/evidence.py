"""Run after capture and recovery. Compares optical results with the simulator."""
from pathlib import Path
import sys
import pickle
import json
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from recover import (measure,invert,moments,clearance,atlas,seeds,reach,XY,STOPS,CAL,
                     BASE,calibration,design,response)
from no_lids import trace,alternate_path

def rival(initial,mom,opts,P,di):
    layer=np.array([initial])
    for i in range(12,24 if di>0 else 0,di):
        j=i+di
        q=opts[min(i,j)]
        dest=P[q] if di>0 else P[q].argsort(axis=1)
        child=dest[:,layer].reshape(-1,8)
        end=XY[child].sum(axis=1)
        ok=(end==mom[j]).all(axis=1)
        if not ok.any():
            dist=np.max(abs(end-mom[j]),axis=1)
            print('first impossible stop',j,'frame',STOPS[j,0],'measured',mom[j],
                  'closest',end[dist.argmin()],'alternatives',len(np.unique(end,axis=0)))
            return
        layer=np.unique(np.sort(child[ok]),axis=0)

def witness(mom,options,P):
    roots=np.concatenate(list(seeds(mom[12])))
    series=[]
    for d in [-1,1]:
        hist=[]
        good,stats=reach(roots,[(12+k*d,12+(k+1)*d) for k in range(12)],mom,options,P,hist)
        print('side',d,'population',stats)
        series.append([np.arange(len(roots))]+hist)
    rows=[np.intersect1d(a,b) for a,b in zip(*series)]
    print('symmetric windows',list(map(len,rows)))
    assert len(rows[-1])==1
    j=max(i for i,q in enumerate(rows) if len(q)>1)
    rival_id=np.setdiff1d(rows[j],rows[-1])[0]
    print('longest symmetric wrong set',roots[rival_id]+1,'radius',j)
    for d in [-1,1]:rival(roots[rival_id],mom,options,P,d)
    print('sole survivor',roots[rows[-1][0]]+1)
    return roots

def chain(par):
    decay=response(par)[0]
    tail=calibration(par)[-1]
    out=[]
    for i in range(64,472):
        tail=decay@tail
        out.append(tail)
    return np.ravel(out)

def run(case):
    D=json.loads(Path(case+'.json').read_text())
    frames=D['frames']
    legal=atlas()
    modes,A,B,P=legal
    truth,index,radius,mom=trace(D,legal)
    cache=Path(case+'.pkl')
    if cache.exists():
        corners,lids=pickle.loads(cache.read_bytes())
    else:
        corners,lids=measure(case+'.mp4')
        cache.write_bytes(pickle.dumps((corners,lids)))
    S,obs,camera=invert(corners,lids)
    actual=np.array([f['slope'] for f in frames])
    error=abs(S-actual)
    M,R,params,W,res=moments(S)
    pe=np.max(abs(M-mom))
    print('camera',camera,'support fit',params)
    print('max slope and moment errors',error.max(),pe,'max arc error',abs(R-radius).max(),
          'forward residual',abs(res).max())
    print('largest stop residual at',np.unravel_index(np.argmax(abs(M-mom)),M.shape))
    exact=[73.8,10.8,34.,14.]
    print('angle-only integration discrepancy',abs(moments(actual)[0]-mom).max())
    # Worst-case sensor-to-knot gain, plus fitting error bound valid on *all*
    # possible integer stop values and rotating payload moment arms.
    W=W[:50]
    scales=np.r_[[18]*50,[4]*48]
    cal_bound=abs(W@(design(exact)-design(params)))@scales+abs(W@(chain(exact)-chain(params)))
    op=np.sum(abs(W),axis=1)
    print('max row 1-norm',op.max(),'max calibration mismatch allowance',cal_bound.max())
    print('universal bound at worst observed slope error',np.max(op*error.max()+cal_bound))
    print('certificate at fixed 0.0020 slope allowance plus residual',np.max(op*.002+cal_bound)+pe)
    print('max allowed sensor error to certify this record',np.min((1-pe-cal_bound)/op))
    cost=clearance(obs,A,B)
    true_cost=cost[np.arange(24),index]
    print('true clearance requirement',true_cost.max())
    print('lid patch bias',max(cKDTree(frames[i]['coords']).query(v)[0].max() for i,v in enumerate(obs) if len(v)))
    options=[np.flatnonzero(r<=.195) for r in cost]
    print('mode counts',list(map(len,options)))
    print('number of underspecified strokes',sum(len(x)>1 for x in options))
    print('true mode inside gate',sum(k in q for k,q in zip(index,options)))
    rounded=np.rint(M).astype(int)
    roots=witness(rounded,options,P)
    print('Static load inversion')
    cal=S[CAL].mean(axis=1)
    predicted=S[STOPS].mean(axis=1)@np.linalg.inv((cal[1::2]-cal[::2])/36)
    print('exact vectors',np.sum((np.rint(predicted)==mom).all(axis=1)),
          'central',predicted[12],'worst error',abs(predicted-mom).max())
    # Give even the single best fit of the visual arc template all stop moments.
    for label,best in [('minimum error',cost.argmin(axis=1)),('most visible midpoint',
                       clearance(obs,A,B,(6,)).argmin(axis=1))]:
        opt=best[:,None]
        print(label,'matches',sum(best==index))
        valid=np.arange(len(roots))
        for d in [-1,1]:
            valid=np.intersect1d(valid,reach(roots,[(12+k*d,12+(k+1)*d) for k in range(12)],
                                        rounded,opt,P)[0])
        print('valid openings',len(valid))
    print('first eight hits',np.isin(truth[12],np.arange(8)).sum())
    print('held-out perturbation')
    rng=np.random.default_rng(650606)
    for scale in [.25,.5,1.0]:
        worst=[];pose=[]
        for trial in range(3):
            t,o,_=invert(corners+rng.uniform(-scale,scale,size=corners.shape),lids)
            y=moments(t)[0]
            worst.append(abs(y-mom).max())
            pose.append(max(np.max(np.linalg.norm(a-b,axis=1)) for a,b in zip(o,obs)
                            if len(a)>0 and a.shape==b.shape))
        print('jitter',scale,'moment max',worst,'max common lid change',max(pose))
    alt=alternate_path(D,legal)
    if alt:
        top=(0.,)
        for i,k in enumerate(alt):
            for j in (3,4,5,7,8,9):
                u=j/12
                angle=.5*np.pi*u*u*(3-2*u)
                centers=XY+A[k]*(np.cos(angle)-1)+B[k]*np.sin(angle)
                for pos in obs[BASE[i]+j]:
                    dist=np.linalg.norm(centers-pos,axis=1)
                    if dist.min()>top[0]:
                        top=(dist.min(),BASE[i]+j,pos,centers[dist.argmin()])
        print('worst incompatible lid, distance frame observed rival',top)

if __name__=='__main__':run(sys.argv[1])
