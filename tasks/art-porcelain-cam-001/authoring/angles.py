"""Sensitivity of the rear readings about the visually fitted poses."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from read import scan,align,channel_samples
import numpy as np
_,views=scan(sys.argv[1])
pose=align(views)
def score(p):
    return .5*(channel_samples(views,p,1)+channel_samples(views,p,-1))
initial=score(pose)
for n in (1,2,3):
    grid=np.arange(-n,n+.01,.5)
    readings=np.stack([score((pose[0]+i,pose[1]+j)) for i in grid for j in grid])
    changed=np.any((readings<130)!=(initial<130),axis=0)
    print(n,len(readings),changed.sum(),round(readings[:,initial<130].max(),2),round(readings[:,initial>=130].min(),2))
