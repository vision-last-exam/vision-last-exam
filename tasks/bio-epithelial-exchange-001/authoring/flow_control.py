"""Ablate integer geometry and perturb the motion weight on frozen inputs."""
from pathlib import Path
import sys
import json
import numpy as np
from scipy.spatial import cKDTree
from stability import ground_truth,assess,task
sys.path.insert(0,str(task/'solution'))
from solve import hypotheses,assign


def scalar(records,tracks):
    # Even with trajectories provided, distance alone has many local near ties.
    k=records.shape[1]
    candidates=[]
    length=[]
    for t in range(33-k):
        a,b=cKDTree(tracks[t]).query_pairs(104,output_type='ndarray').T
        x=tracks[t,b,0]-tracks[t,a,0]
        used=np.abs(x)>=2
        u,v=np.where(x>0,a,b)[used],np.where(x>0,b,a)[used]
        length.append(np.linalg.norm(tracks[t:t+k,u]-tracks[t:t+k,v],axis=2).T)
        candidates.append(np.stack([u,v,np.full(len(u),t)],axis=1))
    cost,index=cKDTree(np.concatenate(length)).query(np.sqrt(records),k=64)
    a,b,t=np.concatenate(candidates)[index].transpose(2,0,1)
    return cost,a,b,t


def main(folder):
    meta=json.loads((task/'environment/assets/probes.json').read_bytes())
    records=np.array([r['squared_distances'] for r in meta['pairs']])
    expected=ground_truth()
    report={}
    for method in ('reference','secondary'):
        centers=np.load(folder/method/'centers.npy')
        cost,a,b,t=scalar(records,centers)
        valid=np.all(np.stack((a,b,t),axis=2)==expected[:,None,:],axis=2)
        entry=dict(local_errors=int((~valid[:,0]).sum()),missing_in_64=int((~valid.any(1)).sum()))
        report[method+'_scalar']=entry
        print(method,entry,flush=True)
    obs=[np.load(folder/'reference'/(name+'.npy')) for name in ('centers','flow','paths')]
    for weight in (.35,.65):
        h=hypotheses(records,*obs,top=72,weight=weight)
        result=np.stack(assign(*h),axis=1)
        n=int((result!=expected).any(1).sum())
        info=dict(errors=n)
        if n==0:
            info.update(assess(*h,expected))
        report[str(weight)]=info
        print(weight,info,flush=True)
    (folder/'controls').mkdir(exist_ok=True,parents=True)
    (folder/'controls/association.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())


if __name__=='__main__':
    main(Path(sys.argv[1]))
