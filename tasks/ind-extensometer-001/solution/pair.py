from pathlib import Path
import json,numpy as np
from scipy.ndimage import binary_erosion

def select(r):
    # The integer open disk of radius ten must be fully inside. Keep only
    # the leftmost and rightmost eligible point per row for the diameter.
    m=np.zeros(512*512,bool)
    for i,n in zip(r[::2],r[1::2]):m[i:i+n]=1
    y,x=np.mgrid[-9:10,-9:10]
    z=binary_erosion(m.reshape(512,512),x*x+y*y<100)
    rows=np.flatnonzero(z.any(axis=1))
    if len(rows)==0:return None
    p=np.unique(np.vstack([np.c_[v[rows],rows] for v in (z.argmax(1),511-z[:,::-1].argmax(1))]),axis=0)
    if len(p)<2:return None
    far=((p[:,None]-p[None,:])**2).sum(2)
    i,j=np.unravel_index(far.argmax(),far.shape)
    return p[[i,j]].tolist()

gt=json.loads(Path(__file__).with_name('visible.json').read_text())
a=[[select(gt[str(v)][str(k)]) for k in range(1,8)] for v in range(1,7)]
Path('answer.json').write_text(json.dumps(a))
