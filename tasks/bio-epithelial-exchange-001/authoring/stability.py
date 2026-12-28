"""Quantify local conflicts and certify a unique global cover in each cost table."""
from pathlib import Path
import json
import sys
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix

task=Path(__file__).resolve().parents[1]


def ground_truth():
    meta=json.loads((task/'authoring/records.json').read_bytes())
    ids=json.loads((task/'authoring/pair_ids.json').read_bytes())
    return np.array([[meta[a][3],meta[b][3],meta[a][1]] for a,b in ids])


def assess(cost,left,right,start,expected):
    n,m=cost.shape
    item=np.stack((left,right,start),axis=2)
    hit=(item==expected[:,None]).all(2)
    assert hit.any(1).all()
    c=np.where(hit,cost,np.inf).min(1)
    winner=cost.argmin(1)
    local=int((~hit[np.arange(n),winner]).sum())
    # A price for each anonymous mark cancels out across complete covers.
    # Find prices making the chosen row strictly cheaper than every other
    # candidate for its record, including possible alternative dates.
    i,j=np.nonzero(~hit)
    row=np.arange(len(i))
    col=np.r_[left[i,j],right[i,j],expected[i,0],expected[i,1],np.full(len(i),2*n)]
    signs=np.repeat([-1.,-1.,1.,1.,1.],len(i))
    A=coo_matrix((signs,(np.tile(row,5),col)),shape=(len(i),2*n+1)).tocsc()
    objective=np.zeros(2*n+1)
    objective[-1]=-1.
    d=cost[i,j]-c[i]
    result=linprog(objective,A_ub=A,b_ub=d,bounds=[(-100.,100.)]*(2*n)+[(None,100.)],method='highs')
    assert result.success
    price=result.x[:-1]
    price_gap=(d+price[left[i,j]]+price[right[i,j]]-price[expected[i,0]]-price[expected[i,1]])
    assert price_gap.min()>1e-6
    same=(left[i,j]==expected[i,0])&(right[i,j]==expected[i,1])
    return dict(records=n,top=m,wrong_local=local,max_rank=int(np.max((cost<c[:,None]).sum(1))+1),
                equal_pair_time_gap=float(d[same].min()),certified_gap=float(price_gap.min()))


def main(folder):
    expected=ground_truth()
    report={}
    for method in ('reference','secondary'):
        p=folder/method
        answer=np.load(p/'assignment.npy')
        assert np.array_equal(answer,expected)
        info=assess(**np.load(p/'hypotheses.npz'),expected=expected)
        report[method]=info
        print(method,info,flush=True)
    (folder/'stability.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())


if __name__=='__main__':
    main(Path(sys.argv[1]))
