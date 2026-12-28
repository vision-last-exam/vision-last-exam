"""Sensitivity to replacing cell segmentation with off-the-shelf optical flow."""
from pathlib import Path
import json
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from skimage.registration import optical_flow_ilk
from stability import task,ground_truth

sys.path.insert(0,str(task/'solution'))
from solve import hypotheses


def move(src,dst,xy):
    flow=optical_flow_ilk(src,dst)
    v=np.array([map_coordinates(channel,xy[:,::-1].T,order=1,mode='nearest')
                for channel in flow[::-1]]).T
    return xy+v


def track(points):
    frames=[]
    for t in range(32):
        with Image.open(task/f'environment/assets/frames/{t:02d}.png') as f:
            frames.append(np.asarray(f).copy())
    observed=points[:,0]
    xy=np.full((len(frames),len(points),2),np.nan)
    xy[observed,np.arange(len(points))]=points[:,1:]
    for t in range(31):
        subset=observed<=t
        xy[t+1,subset]=move(frames[t],frames[t+1],xy[t,subset])
    for t in range(observed.max(),0,-1):
        subset=observed>=t
        xy[t-1,subset]=move(frames[t],frames[t-1],xy[t,subset])
    assert np.isfinite(xy).all()
    return xy


def main(folder):
    data=json.loads((task/'environment/assets/probes.json').read_bytes())
    distances=np.array([v['squared_distances'] for v in data['pairs']])
    paths=track(np.asarray(data['points'],int))
    candidates={}
    for name,tracks in [('pyramidal_lucas_kanade',paths),
                        ('recentered_patches',np.load(folder/'reference/paths.npy'))]:
        h=hypotheses(distances,tracks,np.diff(tracks,axis=0),tracks,top=72)
        candidates[name]=np.stack(h[1:],2)
    answer=json.loads((task/'tests/gt.json').read_bytes())
    participants=set(n for row in answer.values() for n in row['starts'])
    used=np.array([bool(set(row['ids'])&participants) for row in data['pairs']])
    report={}
    target=ground_truth()
    for name,array in candidates.items():
        hit=(array==target[:,None]).all(2)
        report[name]=dict(local_errors=int((~hit[:,0]).sum()),
                          missing_45=int((~hit[:,:45].any(1)).sum()),
                          missing_72=int((~hit.any(1)).sum()),
                          missing_required_72=int((~hit[used].any(1)).sum()))
    (folder/'controls').mkdir(exist_ok=True,parents=True)
    (folder/'controls/tracking.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
    print(report)


if __name__=='__main__':
    main(Path(sys.argv[1]))
