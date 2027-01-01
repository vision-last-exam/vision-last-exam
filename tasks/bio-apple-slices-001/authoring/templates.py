"""Alternatives to solving a global path. Use endpoint templates and assignment."""
import sys
from pathlib import Path
import json
import numpy as np
from scipy.optimize import linear_sum_assignment

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'solution'))
import solver as s
from controls import ASSETS, score


def local_pair(distance):
    cost,g,a,b=s.candidates(distance)
    best=cost.min(axis=0)
    pairs={}
    for j in range(18):
        t=np.argmin(np.where(g==j,best,np.inf))
        i,k=divmod(int(cost[:,t].argmin()),4)
        pairs[s.offset(s.GAPS[j],1)]=[s.LOOSE[a[t]],i]
        pairs[s.offset(s.GAPS[j],2)]=[s.LOOSE[b[t]],k]
    return pairs


def both_ends(distance, other):
    j=np.arange(18)[:,None]
    k=np.arange(36)[None,:]+36
    l=distance[j,k][:,:,[0,3,2,1]]
    r=distance[k,j+18]
    cost=np.stack((l+other*r,r+other*l),axis=1).reshape(36,36,4)
    match=linear_sum_assignment(cost.min(2))
    return {s.offset(s.GAPS[i//2],1+i%2):[s.LOOSE[k],int(cost[i,k].argmin())]
            for i,k in zip(*match)}


def main():
    gold=json.loads((ROOT/'tests/gt.json').read_text())
    runs=[]
    for w in (80,110,140):
        img=s.read_images(ASSETS,w)
        C,T=s.channels(img,radius=5.*w/110.)
        for key,arr in [('gray',s.difference(img.mean(3))),
                        ('rgb',np.mean([s.difference(a) for a in img.transpose(3,0,1,2)],axis=0)),
                        ('colour and structure',(C+T)/2)]:
            for fraction in (0,.25,.5,.75):
                pred=both_ends(arr,fraction)
                runs.append(dict(template=key,width=w,rule='anchor assignment',
                                 far_weight=fraction,**score(pred,gold)))
            pred=local_pair(arr)
            runs.append(dict(template=key,width=w,rule='independent path',
                             distinct=len(set(z[0] for z in pred.values())),**score(pred,gold)))
    print(json.dumps(runs,indent=2))


if __name__=='__main__':
    main()
