"""Reading aid for variant B. Reads only X.png and F.png, never labels or source plates."""
from pathlib import Path
import hashlib,json,math
import cv2 as cv
import numpy as np
root=Path(__file__).resolve().parent
assets=root.parents[1]/'environment/assets'
def read(k):
    return cv.imread(str(assets/(k+'.png')),0)
def body(im,t):
    b=(cv.GaussianBlur(im,(5,5),0)<t).astype('uint8')
    b=cv.morphologyEx(b,cv.MORPH_CLOSE,np.ones((7,7),'uint8'))
    _,ids,stats,_=cv.connectedComponentsWithStats(b)
    return ids==1+np.argmax(stats[1:,cv.CC_STAT_AREA])
def run():
    X=read('X')
    F=np.rot90(read('F')).copy()
    rows=[]
    profiles=[]
    for t in (100,120,140,160,180):
        a=body(X,t);b=body(F,t)
        u=len(a)-1-a[::-1].argmax(axis=0)
        v=b.argmax(axis=0)
        x=np.flatnonzero(a.any(0))
        f=np.flatnonzero(b.any(0))
        def gap(s,lo,hi):
            # vertical translation removed, linear tilt permitted
            i=np.arange(lo,hi+1)
            i=i[(i+s>=f.min())&(i+s<=f.max())]
            h=u[i]-v[i+s]
            z=i-i.mean()
            hc=h-h.mean()
            tilt=np.clip(z@hc/(z@z),-np.tan(np.deg2rad(3)),np.tan(np.deg2rad(3)))
            return round(float(np.sqrt(np.mean((hc-tilt*z)**2))),4)
        def step(arr,offset,l,r,w):
            return float(np.median(arr[l+offset:l+offset+w])-np.median(arr[r+offset:r+offset+w]))
        for s in range(-10,195):
            if s+40<f.min() or s+180>f.max(): continue
            frac=((x[0]+x[-1])/2+s-f[0])/(f[-1]-f[0])
            row=dict(t=t,dx=s,fraction=round(float(frac),5),third="LMR"[int(3*frac)],
                     full=gap(s,x[0],x[-1]),core=gap(s,40,180),
                     shoulder=gap(s,40,85),rest=gap(s,86,180))
            for k,(l,r,w) in enumerate([(40,70,15),(40,70,20),(42,72,12),(40,66,15),(45,75,15)]):
                p,q=step(u,0,l,r,w),step(v,s,l,r,w)
                row['step'+str(k)]=[p,q,round(abs(p-q),2)]
            rows.append(row)
        if t==140:
            profiles.append(dict(upper=u[40:181].tolist(),left=v[43:184].tolist(),right=v[223:364].tolist()))
    return dict(hashes={n:hashlib.sha256((assets/(n+'.png')).read_bytes()).hexdigest() for n in ('X','F')},rows=rows,profiles=profiles)
if __name__=='__main__': print(json.dumps(run(),separators=(',',':')))
