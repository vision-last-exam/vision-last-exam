"""A post-freeze bound over orientation boxes from the independent silhouette fit."""
import sys, json, random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'solution'))
from read import scan, channel_samples, align, projection
from lip import fit
import numpy as np

def bound(views,side,pose,width):
    # Derivative enclosure for an orthographic view. Components A and B rotate
    # with yaw. Use their first derivatives at the box center plus a Taylor bound.
    R=24/(2*np.pi)
    bits=[(k+(.154 if k==0 else -.154 if k==3 else 0))/3 for k in range(4)]
    coords=[]
    for c in range(3):
        a=(c+.5)/3-.064*side
        for b in bits:
            coords.extend([(a,b),(b,a)])
    u,v=np.array(coords).T
    yaw,pitch=side*pose[:,0,None],side*pose[:,1,None]
    x,y=projection(u,v,yaw,pitch,.056)
    a=np.deg2rad(yaw)+np.pi
    b=np.deg2rad(pitch)
    rad=R-.24+.056
    X=rad*np.sin((u-.5)/R)
    Z=rad*np.cos((u-.5)/R)-(R-.12)
    A=X*np.cos(a)+Z*np.sin(a)
    B=Z*np.cos(a)-X*np.sin(a)
    # dx/da = B. dy/da = A sin b. dy/db = -(v-.5)sin b-B cos b.
    # Each second partial derivative is bounded by unit length, since the
    # surveyed material point lies within one sector length of the pivot.
    w=np.deg2rad(width)
    hx=256*(np.abs(B)*w+.5*w*w)
    hy=256*((np.abs(A*np.sin(b))+np.abs((v-.5)*np.sin(b)+B*np.cos(b)))*w+2*w*w)
    image=views[27 if side==1 else 33][:,:,:,1]
    low=np.full_like(x,np.inf)
    high=-low
    start_x=np.ceil(x-hx-.5).astype(int)
    stop_x=np.floor(x+hx+.5).astype(int)
    start_y=np.ceil(y-hy-.5).astype(int)
    stop_y=np.floor(y+hy+.5).astype(int)
    for di in range(1+(stop_x-start_x).max()):
        for dj in range(1+(stop_y-start_y).max()):
            i=np.minimum(start_x+di,stop_x)
            j=np.minimum(start_y+dj,stop_y)
            z=np.mean([image[np.arange(len(image))[:,None],j+m,i+n]
                       for m in range(-1,2) for n in range(-1,2)],axis=0)
            low=np.minimum(low,z)
            high=np.maximum(high,z)
    return low,high

if __name__=='__main__':
    _,views=scan(sys.argv[1])
    heights=align(views)
    deep=sum(channel_samples(views,heights,t) for t in (-1,1))<260
    pose=.5*(np.stack([fit(img)[0] for img in views[27]])+np.stack([fit(img[::-1,::-1])[0] for img in views[33]]))
    for width in [.5,1.]:
        lo,hi=[(a+b)*.5 for a,b in zip(bound(views,1,pose,width),bound(views,-1,pose,width))]
        print('Width, max deep, min shallow, uncertain',width,hi[deep].max(),lo[~deep].min(),
               ((lo<130)&(hi>=130)).sum())
    # Compare only after the bound.
    if len(sys.argv)>2:
        seed=json.loads(Path(sys.argv[2]).read_text())['seed']
        def setting(i):
            randomizer=random.Random(seed*9203+i)
            return randomizer.uniform(25,43), randomizer.uniform(23,37)
        print('Max pose deviations from physical settings',np.max(abs(pose-[setting(i) for i in range(192)]),axis=0))
