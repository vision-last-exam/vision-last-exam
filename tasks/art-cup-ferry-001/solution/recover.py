"""Self-contained occlusion-aware, set-valued inverse for a kinetic pool."""
import itertools as it
from pathlib import Path
import json, os
import numpy as np
import cv2
from scipy.optimize import least_squares
cv2.setNumThreads(1)
F=1830
O=np.array([720,475.2])-.5
DISCS=np.array([[-1,-1],[1,-1],[-1,1],[1,1]])*3.35
XY=np.array([(i-2.5,j-2.5) for j in range(6) for i in range(6)])
BASE=72+16*np.arange(24)+16*(np.arange(24)>=12)
STOPS=np.r_[np.arange(68,72)[None,:],BASE[:,None]+np.arange(12,16)]
CAL=np.arange(16,48).reshape(4,8)

def camera(a,b):
    s,c=np.sin(a),np.cos(a)
    t,k=np.sin(b),np.cos(b)
    return np.array([[c,s,0],[s*t,-c*t,-k],[-s*k,c*k,-t]])

def plumb(v):
    c=(1-v@v)**.5
    A=np.empty((3,3))
    A[:2,:2]=np.eye(2)-np.outer(v,v)/(1+c)
    A[2,:2]=v
    A[:2,2]=-v
    A[2,2]=c
    return A

def project(p,R,d,h=0.):
    uv=p@R[:,:2].T+h*R[:,2]
    return O+F*uv[:,:2]/(d+uv[:,2:])
def rectify(p,R,d,h):
    rays=(p-O)@R[:2]+F*R[2]
    origin=-d*R[2]
    return origin[:2]+rays[:,:2]*((h-origin[2])/rays[:,2:])

def contours(mask):
    return cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]

def measure(path):
    cap=cv2.VideoCapture(str(path),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
    corners=[]
    lids=[]
    while True:
        ok,img=cap.read()
        if not ok:break
        mask=cv2.inRange(cv2.cvtColor(img,cv2.COLOR_BGR2HSV),(65,110,70),(80,255,185))
        shapes=contours(cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8)))
        # After installation a bronze wing crosses the rear left corner.
        dressed=len(corners)>=48
        if dressed:
            shapes=[a for a in shapes if cv2.boundingRect(a)[0]>700 or cv2.boundingRect(a)[1]>410]
        disks=sorted(shapes,key=cv2.contourArea,reverse=True)[:3 if dressed else 4]
        assert cv2.contourArea(disks[-1])>95
        q=np.array([cv2.fitEllipse(cv2.convexHull(a))[0] for a in disks])
        p=q[np.argsort(q[:,1])]
        if dressed:
            corners.append(np.vstack([sorted(p[1:].tolist()),[0.,0.],p[0]]))
        else:
            corners.append(np.vstack([sorted(p[j:j+2].tolist()) for j in (2,0)]))
        mask=cv2.inRange(img,(212,214,205),(255,255,255))
        obs=[]
        for a in contours(mask):
            m=cv2.moments(a)
            if m['m00']>100:
                obs.append([m['m10']/m['m00'],m['m01']/m['m00'],m['m00']])
        lids.append(np.array(obs).reshape(-1,3))
    cap.release()
    return np.array(corners),lids

def invert(corners,lids):
    flat=corners[:16].mean(axis=0)
    def home(z):return (project(DISCS,camera(*z[:2]),z[2])-flat).ravel()
    a,b,d=least_squares(home,[.25,.7,18]).x
    R=camera(a,b)
    slopes=[];cloud=[]
    for q,shapes in zip(corners,lids):
        gate=[0,1,3] if len(slopes)>=48 else [0,1,2,3]
        def err(s):
            return (project(DISCS,R@plumb(s),d)-q)[gate].ravel()
        v=least_squares(err,np.zeros(2),max_nfev=6).x
        slopes.append(v)
        T=R@plumb(v)
        # Correct the lid-centroid parallax. Retain substantial porcelain patches.
        p=rectify(shapes[:,:2],T,d,.216)
        J=np.stack([rectify(shapes[:,:2]+w,T,d,.216)-p for w in np.eye(2)],axis=-1)
        area=np.abs(np.linalg.det(J))*shapes[:,2]
        cloud.append(p[(area>=.035)&(area<.109)])
    slopes=np.array(slopes)
    return slopes,cloud,(a,b,d)

def response(parameters):
    # s dot = -inv(C) (K s + M). Return homogeneous and step responses.
    a,b,x,y=parameters
    K=np.array([[a,b],[b,a]])
    cinv=np.diag([1/x,1/y])
    lam,U=np.linalg.eig(-cinv@K/16)
    Ui=np.linalg.inv(U)
    decay=(U*np.exp(lam))@Ui
    step=(decay-np.eye(2))@np.linalg.inv(K)
    return decay,step,lam,U,Ui,cinv

def calibration(par):
    decay,B,*_=response(par)
    y=np.zeros(2)
    samples=[]
    for load in ([-18,0],[18,0],[0,-18],[0,18],[0,0],[0,0]):
        for i in range(8):
            y=decay@y+B@load
            samples.append(y)
    return np.array(samples)

def design(par):
    decay,B,lam,U,Ui,cinv=response(par)
    # Current moment m(t)=(1-sin)m0+sin*m1+(sin+cos-1)*A,
    # where A is the total initial radius vector of loaded rotating cups.
    # Apply the exact same transfer operator to each scalar basis.
    frac=(np.arange(80)+.5)/80
    H=-((U*np.exp((1-frac[:,None,None])*lam))@Ui@cinv)/(16*len(frac))
    parts=[]
    for j in range(1,13):
        u=(j-1+frac)/12
        a=.5*np.pi*u*u*(3-2*u)
        w=np.array([1-np.sin(a),np.sin(a),np.sin(a)+np.cos(a)-1])
        parts.append(np.einsum('ij,jab->iab',w,H))
    state=np.zeros((2,98))
    measurements=[]
    for t in range(64,472):
        state=decay@state
        i=np.searchsorted(BASE,t,'left')-1
        j=t-BASE[i]
        if i<0 or j>12:
            k=2*(i+1)
            state[:,k:k+2]+=B
        else:
            for k,block in zip((i,i+1,25+i),parts[j-1]):
                state[:,2*k:2*k+2]+=block
        measurements.append(state)
    return np.concatenate(measurements,axis=0)

def moments(slopes):
    # Fit mechanical coefficients to the *calibration* only.
    fit=least_squares(lambda p: (calibration(p)-slopes[16:64]).ravel(),
                      [75.,0.,25.,25.],bounds=([25,-20,2,2],[220,20,150,150]),
                      gtol=1.e-13,ftol=1.e-13)
    par=fit.x
    op=design(par)
    decay=response(par)[0]
    tail=calibration(par)[-1]
    clean=[]
    for s in slopes[64:]:
        tail=decay@tail
        clean.append(s-tail)
    response_data=np.array(clean).ravel()
    weights=np.linalg.pinv(op)
    est=weights@response_data
    residual=op@est-response_data
    return est[:50].reshape(-1,2),est[50:].reshape(-1,2),par,weights,residual

def atlas():
    # Distinct *signed* modes, coalescing the duplicate descriptions of regular grids.
    modes={}
    for vert in [False,True]:
        for offset in [0,1]:
            for starts in it.product([0,1],repeat=3-offset):
                centers=[(i-2,j-2) if not vert else (j-2,i-2)
                         for j,b in zip(range(offset,5,2),starts) for i in range(b,5,2)]
                for signs in it.product([1,-1],repeat=len(centers)):
                    key=tuple(sorted(zip(centers,signs)))
                    modes[key]=key
    modes=list(modes)
    # Position of any vessel on a stroke is p+A*(cos(theta)-1)+B*sin(theta).
    A=np.zeros([len(modes),36,2])
    B=np.zeros_like(A)
    for k,mode in enumerate(modes):
        for c,s in mode:
            r=XY-c
            q=(np.abs(r)<1).all(axis=1)
            A[k,q]=r[q]
            B[k,q]=np.stack([-r[q,1],r[q,0]],axis=1)*s
    dest=(XY-A+B+2.5).astype(int)@np.array([1,6])
    return modes,A,B,dest

def clearance(cloud,A,B,phases=(3,4,5,7,8,9)):
    costs=np.zeros((len(BASE),len(A)))
    # Reject only if an actually observed lid has nowhere to go.
    # Unseen lids under the roofs impose no constraint.
    for j in phases:
        u=j/12
        ang=.5*np.pi*u*u*(3-2*u)
        pts=XY+A*(np.cos(ang)-1)+B*np.sin(ang)
        # All local patterns draw on the same small set of possible arcs.
        k,idx=np.unique(pts.reshape(-1,2).round(7),return_inverse=True,axis=0)
        idx=idx.reshape(pts.shape[:2])
        present=np.zeros([len(pts),len(k)],bool)
        present[np.arange(len(pts))[:,None],idx]=True
        for i,base in enumerate(BASE):
            for obs in cloud[base+j]:
                sep=np.linalg.norm(k-obs,axis=1)
                order=sep.argsort()
                lower=sep[order[0]]
                costs[i]=np.maximum(costs[i],lower)
                bad=~present[:,order[0]]
                for t in order[1:]:
                    if sep[t]>.55:
                        costs[i,bad]=np.maximum(costs[i,bad],.55)
                        break
                    costs[i,bad]=np.maximum(costs[i,bad],sep[t])
                    bad&=~present[:,t]
                    if not bad.any():break
    return costs

def seeds(m):
    # Meet in the middle over occupied berth sets, indexed by twice the static moments.
    def halves(start):
        data={}
        for r in range(9):
            a=np.array(list(it.combinations(range(start,start+18),r)),dtype=np.int8)
            vals=(XY[a].sum(axis=1)*2).astype(int)
            for j,k in enumerate(map(tuple,vals)):
                data.setdefault((r,*k),[]).append(a[j])
        return data
    left,right=halves(0),halves(18)
    for (r,u,v),subset in left.items():
        comp=right.get((8-r,2*m[0]-u,2*m[1]-v))
        if comp is not None:
            yield np.c_[np.repeat(subset,len(comp),axis=0),np.tile(comp,(len(subset),1))]

def reach(roots,steps,mom,options,dest,progress=None):
    index=np.arange(len(roots))
    layer=roots
    stats=[len(index)]
    for prev,nxt in steps:
        buf=[];idx=[]
        for k in options[min(prev,nxt)]:
            perm=dest[k] if nxt>prev else dest[k].argsort()
            after=perm[layer]
            keep=(XY[after].sum(axis=1)==mom[nxt]).all(axis=1)
            if keep.any():
                buf.append(after[keep]);idx.append(index[keep])
        if not buf:
            return np.empty(0,int),stats+[0]
        layer=np.concatenate(buf)
        index=np.concatenate(idx)
        if len(buf)>1:
            z=np.c_[index,np.sort(layer,axis=1)]
            z=np.unique(z,axis=0)
            layer=z[:,1:];index=z[:,0]
        surviving=np.unique(index)
        if progress is not None:progress.append(surviving)
        stats.append(len(surviving))
    return np.unique(index),stats

def solve(moment,cloud,atlas_data,detail=False):
    modes,A,B,dest=atlas_data
    cost=clearance(cloud,A,B)
    opt=[np.where(r<=.195)[0] for r in cost]
    observed=moments(moment)[0]
    mom=np.rint(observed).astype(int)
    roots=np.concatenate(list(seeds(mom[12])))
    before,bstat=reach(roots,zip(range(12,0,-1),range(11,-1,-1)),mom,opt,dest)
    after,astat=reach(roots,zip(range(12,24),range(13,25)),mom,opt,dest)
    result=roots[np.intersect1d(before,after)]+1
    if detail:
        print('signed schedules per stroke:',list(map(len,opt)))
        print('largest stop residual:',abs(observed-mom).max())
        print('surviving intermission sets, backward:',bstat,'forward:',astat)
        print(result[:5],len(result))
    return result

if __name__=='__main__':
    root=Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    moment,cloud,_=invert(*measure(root/'garden.mp4'))
    result=solve(moment,cloud,atlas(),True)
    assert len(result)==1
    (root/'answer.json').write_text(json.dumps({'loaded':result[0].tolist()})+'\n')
