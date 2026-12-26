import json,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt
from scipy.spatial import ConvexHull,QhullError
from scipy.spatial.distance import pdist

def geometry(runs):
    mask=np.zeros(512*512,bool)
    for a,n in zip(runs[::2],runs[1::2]):
        mask[a:a+n]=True
    sq=np.rint(distance_transform_edt(np.pad(mask.reshape(512,512),1))[1:-1,1:-1]**2).astype(np.int64)
    pts=np.argwhere(sq>=100)
    if len(pts)<2:return sq,None
    try:
        pts=pts[ConvexHull(pts).vertices]
    except QhullError:
        # Includes a two-point set or a collinear set.
        pts=pts[[0,-1]]
    return sq,int(pdist(pts,'sqeuclidean').max())

def evaluate(a,gt):
    if type(a)!=list or len(a)!=6:raise ValueError()
    details=[];available=wrong=unsafe=good=0
    for j,row in enumerate(a,1):
        if type(row)!=list or len(row)!=7:raise ValueError()
        data=[]
        for k,p in enumerate(row,1):
            sq,span=geometry(gt[str(j)][str(k)])
            available+=int(span is not None)
            wrong+=int((p is None)!=(span is None))
            item=dict(nominal_sq=span)
            if p is not None:
                if type(p)!=list or len(p)!=2 or p[0]==p[1]:raise ValueError()
                if any(type(z)!=list or len(z)!=2 or any(type(n)!=int or not 0<=n<512 for n in z) for z in p):raise ValueError()
                clear=[int(sq[y,x]) for x,y in p]
                unsafe+=sum(z<25 for z in clear)
                width=sum((x-y)**2 for x,y in zip(*p))
                good+=int(span is not None and 100*width>=49*span)
                item.update(clearance_sq=clear,span_sq=width)
            data.append(item)
        details.append(data)
    needed=85*available//100
    return dict(reward=int(not wrong and not unsafe and good>=needed),available=available,wrong_availability=wrong,unsafe_points=unsafe,long_enough=good,required=needed,details=details)

src,log=map(Path,sys.argv[1:])
gt=json.loads(Path(__file__).with_name('gt.json').read_text())
try:
    if src.is_symlink() or not src.is_file() or src.stat().st_size>65536:raise ValueError()
    result=evaluate(json.loads(src.read_text('utf-8')),gt)
except (OSError,RecursionError,OverflowError,ValueError):
    result=dict(reward=0,invalid=True)
(log/'report.json').write_text(json.dumps(result,indent=2)+'\n')
(log/'reward.txt').write_text(str(result['reward'])+'\n')
