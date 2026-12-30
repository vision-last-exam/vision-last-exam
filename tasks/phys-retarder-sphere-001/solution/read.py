"""Radiometric calibration and kinematic measurements, from the movie alone."""
import cv2 as cv
import numpy as np
from scipy.spatial.transform import Rotation
import optics
from pathlib import Path
import json, sys
cv.setNumThreads(1)

def glass(camera_margin=.125):
    x,y,z=np.eye(3)
    views=np.array([(y,z,x),(z,x,y),(x,y,z),(-y,z,-x),(-z,x,-y),(-x,y,-z)])
    yy,xx=np.indices((360,360))
    dx,dy=(xx+.5-180)/155,(180-yy-.5)/155
    valid=(dx*dx+dy*dy)<1
    normals=np.stack([dx,dy,np.sqrt(np.maximum(0,1-dx*dx-dy*dy))],axis=-1)
    for v in optics.rays:
        i=(views[:,2]@v).argmax()
        m=valid & (normals@(views[i]@v)>np.cos(camera_margin))
        yield yy[m]+(i%3)*360,xx[m]+1560*(i//3)

def trajectories():
    # The master only supplies input strokes. Follow projected cabochons on
    # its front over the stroke, including before and after the halfway pose.
    delta=np.arange(-6,7)
    yy,xx=np.meshgrid(delta,delta)
    m=xx**2+yy**2<=36
    for phase in range(1,6):
        positions=[]
        for axis in optics.poles:
            pts=Rotation.from_rotvec(axis*phase/6).apply(optics.rays)
            sites=pts[pts[:,2]>2/3]
            y=(540-sites[:,1]*406).astype(int)
            x=(960+sites[:,0]*406).astype(int)
            positions.append((y[:,None]+yy[m],x[:,None]+xx[m]))
        yield positions

def read(path,camera_margin=.125):
    caps=list(glass(camera_margin))
    cols=list(trajectories())
    cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    if not cap.isOpened():
        cap=cv.VideoCapture(str(path))
    frames=[]
    scores=[]
    for b in range(40):
        movement=[]
        for k in range(8):
            ok,f=cap.read()
            assert ok
            if 1<=k<=5:
                evidence=[]
                for y,x in cols[k-1]:
                    a=f[y,x].astype(float)
                    red=a[:,:,2]>2*np.maximum(a[:,:,0],a[:,:,1])
                    evidence.append(((red.mean(axis=1)>.5).sum(),len(y)))
                movement.append(evidence)
            if k==7:
                frames.append([f[y,x,1].astype(float) for y,x in caps])
        scores.append(movement)
    cap.release()
    hits,total=np.moveaxis(np.array(scores),-1,0)
    scores=hits/total
    by_motion=hits.sum(axis=1)/total.sum(axis=1)
    margins=np.sort(by_motion,axis=1)
    print('Drive evidence, weakest true, strongest other, minimum gap',
        margins[:,-1].min(),margins[:,-2].max(),np.diff(margins[:,-2:]).min())
    assert np.all((by_motion>.5).sum(axis=1)==1)
    pulses=optics.poles[by_motion.argmax(axis=1)]
    data=[]
    minimum=[]
    for n in range(60):
        trace=np.array([r[n] for r in frames])
        h,u,v=[trace[j:11:3].mean(axis=0) for j in range(3)]
        mid=(h+v)/2
        basis=np.stack([h-mid,u-mid],axis=1)
        minimum.append(np.linalg.svd(basis,compute_uv=False)[1]/np.sqrt(len(mid)))
        observed=np.linalg.lstsq(basis,(trace[11:]-mid).T,rcond=None)[0].T
        gain=np.linalg.norm(basis,axis=1)
        observed[-1]=(trace[-1]-mid)@gain/(gain@gain)*np.array([1,-1])
        data.append(observed)
    q=np.stack(data,axis=1)
    err=(np.abs(q[:-1])[...,None]-np.array([1,3,5])/np.sqrt(35))
    print('Minimum normalized sensor singular value',min(minimum))
    print('Maximum projection residuals',np.abs(err).min(axis=-1).max(),abs(abs(q[-1])-1/np.sqrt(3)).max())
    return pulses,pack(q),scores

def pack(q):
    out=np.concatenate([.5+.5*q,.5-.5*q],axis=-1)
    out[-1,:,2:]=out[-1,:,:2]
    return out

if __name__=='__main__':
    root=Path(sys.argv[1])
    pulses,measure,_=read(root/'dome.mp4')
    result=optics.solve(pulses,measure)
    (root/'answer.json').write_text(json.dumps({'stalled':result})+'\n')
