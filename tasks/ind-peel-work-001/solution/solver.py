"""Invert a local opening profile for a pin-loaded double cantilever."""
import json, os
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import least_squares

def width(photo, cut=87):
    a = cv2.GaussianBlur(photo.astype('f'), (19,7), 3., sigmaY=.9)
    _, lab, stats, _ = cv2.connectedComponentsWithStats((a>cut).astype('uint8'))
    ids = [i for i, (x,y,w,h,n) in enumerate(stats) if i and w>0.96*a.shape[1] and y>8 and n>5000]
    mask = np.isin(lab, ids)
    def crossing(g,m):
        r = np.argmax(m,axis=0)
        j = np.arange(len(r))
        return r-(g[r,j]-cut)/np.maximum(1., g[r,j]-g[r-1,j])
    return len(a)-1-crossing(a,mask)-crossing(a[::-1],mask[::-1])

def profile(gap, axis=480., trim=6, stride=3):
    x = np.arange(trim,len(gap)-trim,stride)
    s = axis-x
    def residual(t):
        a,d=t
        u=np.minimum(1.,s/a)
        return d*(1.-1.5*u+.5*u**3)-gap[x]
    a,d = least_squares(residual,[800.,max(5.,np.median(gap)*2)], loss='soft_l1',
                        bounds=([300,.01],[2500,500])).x
    return float(a),float(d)

def measurements(frames, cut=87, **kwargs):
    base = width(frames[0],cut)
    return np.asarray([profile(width(f,cut)-base,**kwargs) for f in frames[1:]])

def report(profiles):
    length, aperture = profiles.T
    delta=aperture*(6.133692/aperture[0])
    force=134.452*(aperture/aperture[0])*(length[0]/length)**3
    work=np.dot(np.diff(delta[1:]),(force[1:-1]+force[2:])/2)
    return dict(work_mJ=float(work),end_N=float(force[-1])),delta,force

def read_frames(root):
    files=['closed.png','cal.png']+[f'view{i:02d}.png' for i in range(1,24)]
    return [cv2.imread(str(Path(root)/k),cv2.IMREAD_GRAYSCALE) for k in files]

if __name__=='__main__':
    w=Path(os.environ.get("VLE_WORKSPACE_DIR","/workspace"))
    result=report(measurements(read_frames(w)))[0]
    (w/'answer.json').write_text(json.dumps(result),encoding="utf8")
