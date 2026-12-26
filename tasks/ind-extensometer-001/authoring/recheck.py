import json,ctypes as c,numpy as np
from pathlib import Path
gt=json.loads((Path(__file__).parents[1]/'tests/gt.json').read_text())
parts=[12,9,14,4,1,13,10]
triangles=[]
for i in range(19):
    mesh=np.load(f'Follower{i}.npz')
    triangles.append(np.ascontiguousarray(mesh['v'][mesh['f']],dtype=np.float64))
check=c.CDLL('./recheck.so').check
P=c.c_void_p
check.argtypes=[c.c_int,P,P,P,c.c_double,c.c_double,c.c_double,c.c_ubyte,P,P]
check.restype=None
for j,angles in enumerate([(72,14,18),(105,139,31),(31,-67,27),(199,-29,23),(10,46,-23),(-68,2,77)],1):
    x,y,z=np.radians(angles)
    S=np.sin;C=np.cos
    R=np.array([[C(z),-S(z),0],[S(z),C(z),0],[0,0,1]])@np.array([[C(y),0,S(y)],[0,1,0],[-S(y),0,C(y)]])@np.array([[1,0,0],[0,C(x),-S(x)],[0,S(x),C(x)]])
    v=np.concatenate(triangles).reshape(-1,3)@R.T
    center=(v.min(0)+v.max(0))/2
    scale=.91*512/np.ptp(v[:,:2],axis=0).max()
    u=np.indices((512,512))[::-1].reshape(2,-1).T
    origin=np.ascontiguousarray(np.c_[(u-255.5)/scale+center[:2],np.full(len(u),1000.)]@R)
    hit=np.zeros(len(u),np.uint8)
    dist=np.full(len(u),np.inf)
    for i,t in enumerate(triangles):
        check(len(t),t.ctypes.data,R.ctypes.data,origin.ctypes.data,scale,*center[:2],parts.index(i)+1 if i in parts else 0,hit.ctypes.data,dist.ctypes.data)
    ref=np.zeros_like(hit)
    for k,r in gt[str(j)].items():
        for pos,l in zip(r[::2],r[1::2]):
            assert not ref[pos:pos+l].any()
            ref[pos:pos+l]=int(k)
    print(j,len(ref),np.count_nonzero(ref!=hit),np.bincount(hit).tolist(),flush=True)
