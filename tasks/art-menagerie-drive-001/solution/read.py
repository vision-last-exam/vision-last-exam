"""Pixel-only readings of the cast, detents and moving weights."""
import os
for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','VECLIB_MAXIMUM_THREADS'):
    os.environ[var]='1'
from pathlib import Path
import cv2, numpy as np
from scipy.optimize import linear_sum_assignment
cv2.setNumThreads(1)

def decode(path):
    cap=cv2.VideoCapture(str(path),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
    pics,wear,history,raised=[],[],[],[]
    levels=[]
    for i in range(16*49+16*16):
        assert cap.grab()
        a=i<16*49
        index=i%49 if a else (i-16*49)%16
        if a and index%6 or not a and index!=12:continue
        ok,frame=cap.retrieve()
        assert ok
        im=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB).reshape(8,192,8,192,3).transpose(0,2,1,3,4).reshape(64,192,192,3)
        if a:
            # The gold lift shelf spans each cubicle's centre.
            hi=im[:,140:147,54:118,:2].mean((1,2,3))
            lo=im[:,172:179,54:118,:2].mean((1,2,3))
            up=(hi>lo).astype(int)
            levels.extend(abs(hi-lo))
            history.append(up)
            if not index:
                pics.extend([f[dy:dy+114] for f,dy in zip(im,32*(1-up))])
        else:
            wear.extend(im[:,:114])
            raised.extend(im[:,95:148,:42])
    cap.release()
    # Each colour-neutral bright rim travels with an attached washer.
    bands=np.asarray(raised)
    luma=bands[...,0].astype(float)*.5+bands[...,1]*.5
    rim=np.stack([luma[:,4+9*j:9+9*j,15:34].mean((1,2)) for j in range(5)],1)
    mass=(rim>110).sum(1)
    strokes=np.asarray(history).reshape(16,9,64).transpose(0,2,1).reshape(-1,9)
    print('Smallest separation between shelves',min(levels))
    print('Washer reads',np.bincount(mass),'minimum intensity margin',abs(rim-110).min())
    assert (strokes[:,0]==strokes[:,-1]).all()
    return np.array(pics),np.array(wear),strokes,mass
def patch(tiles,prop):
    x,y,r=(146,65,40) if prop else (54,50,46)
    return tiles[:,y-r:y+r,x-r:x+r]
def features(tiles,prop):
    block=patch(tiles,prop)
    radius=block.shape[1]//2
    z=np.asarray([cv2.resize(b,(32,32),interpolation=cv2.INTER_AREA) for b in block],np.float32)
    z=(z.max(3)-48)/148
    z=z.clip(0,1)**.58
    y,x=np.mgrid[-15.5:16.5,-15.5:16.5]
    mask=np.clip((15.4-np.hypot(x,y))*.8,0,1)
    width=4 if prop else 6
    mask[(y>10)&(abs(x)<width)]=0
    return (z*mask).astype(np.float32)
def rotated(z,angle):
    m=cv2.getRotationMatrix2D((15.5,15.5),angle,1.)
    # Parallel resampling of 128 separate patches at a time
    return np.concatenate([cv2.warpAffine(p.transpose(1,2,0),m,(32,32)).transpose(2,0,1)
                          for p in np.split(z,8)])
def norm(x):
    x=x.reshape(len(x),-1)
    return x/np.sqrt((x*x).sum(1,keepdims=True)+.0001)
def affinities(z,prop,front):
    ref=norm(z)
    scores=np.zeros((len(z),len(z)),np.float32)
    for a in range(0,73 if prop else 55,4):
        dst=rotated(z,a)
        scores=np.maximum(scores,norm(dst)@ref.T)
        if prop or not front:
            scores=np.maximum(scores,norm(dst[:,:,::-1])@ref.T)
            if a:scores=np.maximum(scores,norm(rotated(z[:,:,::-1],a))@ref.T)
    return np.maximum(scores,scores.T)


def center(tiles,obj,normrad=True):
    block=patch(tiles,obj)
    radius=block.shape[1]//2
    z=np.asarray([cv2.resize(b,(42,42),interpolation=cv2.INTER_AREA) for b in block],np.float32)
    z=(z.max(3)-48)/130
    z=z.clip(0,1.25)**.61
    y,x=np.mgrid[-20.5:21.5,-20.5:21.5]
    mask=np.clip((20.5-np.hypot(x,y))*.8,0,1)
    width=3.5 if obj else 7
    mask[(y>12)&(abs(x)<width)]=0
    z=(z*mask).astype(np.float32)
    result=[]
    for u in z:
        mass=u.clip(0,.35)
        dy=(mass*y).sum()/mass.sum()
        dx=(mass*x).sum()/mass.sum()
        sigma=np.sqrt((((x-dx)**2+(y-dy)**2)*mass).sum()/mass.sum())
        sf=(9.7/sigma)**.65*.84 if normrad else .75
        rr=cv2.warpAffine(u,np.float32([[sf,0,15.5-(20.5+dx)*sf],[0,sf,15.5-(20.5+dy)*sf]]),(32,32))
        if normrad:
            rr=rr+.75*(rr-cv2.GaussianBlur(rr,(7,7),1.55))
        result.append(rr)
    return np.array(result)
def canonical(tiles,obj=False):
    pix=patch(tiles,obj).max(-1).astype(np.float32)
    xs=[]
    for u in pix:
        level=np.percentile(u,96)
        q=np.clip((u-52)/(level-52),0,1.3)
        q=q**.47
        q=cv2.resize(q,(36,36),interpolation=cv2.INTER_AREA)
        q=.65*q+1.65*(q-cv2.GaussianBlur(q,(9,9),2))
        q=cv2.resize(q,(32,32))
        y,x=np.mgrid[-15.5:16.5,-15.5:16.5]
        mask=np.clip((15.4-np.hypot(x,y))*.9,0,1)
        mask[(y>10)&(abs(x)<5)]=0
        xs.append(q*mask)
    return np.float32(xs)
def detailed(z,idx,prop=False):
    # Refine affine correspondence on the candidate profile pairs
    pts=np.where(idx)
    N=len(pts[0])
    best=np.zeros(N,np.float32)
    orient=np.zeros(N,int)
    target=z.reshape(len(z),-1)
    cache=[]
    for flip in (False,True):
        ip=z[:,:,::-1] if flip else z
        for a in range(-72,73,8):
            A=rotated(ip,a)
            cache.append(A)
            score=(norm(A)@norm(z).T)[pts]
            take=score>best
            best[take]=score[take]
            orient[take]=len(cache)-1
    print('optimized',N,flush=True)
    raw=np.array(cache)
    quality=np.zeros(idx.shape,np.float32)
    th=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,12,.001)
    for m,(i,j) in enumerate(zip(*pts)):
        warp=np.eye(2,3,dtype=np.float32)
        try:
            corr,warp=cv2.findTransformECC(z[j],raw[orient[m],i],warp,cv2.MOTION_AFFINE,th,None,3)
        except cv2.error: continue
        if .55<np.linalg.det(warp[:,:2])<1.7 and np.max(abs(warp[:,:2]-np.eye(2)))<.45:
            quality[i,j]=max(quality[i,j],corr)
    return np.maximum(quality,quality.T)

def graph(S,r=6):
    d=1.-np.clip(S,0,1)
    np.fill_diagonal(d,1.)
    scale=np.partition(d,r,1)[:,r,None]
    W=np.exp(-1.8*d*d/(scale*scale.T))
    return W/W.sum(1,keepdims=True)
def seeds(G):
    # Maximise coverage in short random walks
    R=np.eye(len(G),dtype=np.float32)
    for _ in range(7):R=.19*R+.81*G@R
    R=R/np.maximum(R.max(1,keepdims=True),1e-6)
    candidates=[]
    remain=np.ones(len(G),np.float32)
    for j in range(160):
        sel=(remain@R).argmax()
        candidates.append(sel)
        remain*=1-R[:,sel]
        R[:,sel]=0
    return np.array(candidates)
def solve(G,manual):
    support=np.zeros((len(G),32),np.float32)
    for q,label in manual:support[q,label]=1
    anchor=support.sum(1)>0
    prior=support.copy()
    for _ in range(28):
        prior=G@prior
        prior[anchor]=support[anchor]
    return support,prior
def joint(G,P):
    bindings=[]
    for g,p in zip(G,P):
        a,b=p
        m=a.sum(1)>0
        bindings.append((a,m))
    Q=[b.copy() for a,b in P]
    for step in range(12):
        score=np.log(Q[0]+.0001)[:,:,None]+np.log(Q[1]+.0001)[:,None,:]
        pair=linear_sum_assignment(-score.reshape((1024,-1)))[1]
        X=[pair//32,pair%32]
        for j in (0,1):
            a,m=bindings[j]
            elem=(X[j][:,None]==np.arange(32)).astype(np.float32)
            trans=G[j]@(.65*elem+.35*Q[j])
            Q[j]=.90*trans+.10*P[j][1]
            Q[j][m]=a[m]
    return X,score.reshape(1024,1024)

def similarities(tiles,i):
    # Keep the raw coordinates and a second, recentred measurement. For the
    # metallic heads use a further local affine check on plausible neighbours.
    raw=affinities(features(tiles,i%2),i%2,i//2)
    adjusted=affinities(center(tiles,i%2),i%2,i//2)
    if i:
        return .5*(raw+adjusted)
    z=canonical(tiles)
    edge=affinities(z,False,False)
    gate=np.zeros((len(tiles),len(tiles)),bool)
    for mat in [edge,raw,adjusted]:
        np.fill_diagonal(mat,0)
        np.put_along_axis(gate,np.argsort(-mat)[:,:22],True,axis=1)
    local=detailed(z,np.triu(gate|gate.T,1))
    return .45*edge+.55*np.maximum(local,.8*edge)
