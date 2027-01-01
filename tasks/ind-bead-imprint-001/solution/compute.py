"""Recover 3D rotations from contact colors without orientation anchors."""
from pathlib import Path
import json,os
import numpy as np
import cv2 as cv
from scipy.spatial.transform import Rotation as R

def upnorm(feat,sign=1):
 n=np.dstack([feat,np.full(feat.shape[:2],sign,dtype='f')])
 n/=np.linalg.norm(n,axis=2,keepdims=True);return n


def md(x):
 z=np.zeros(len(x))
 a,b,c=x.T
 return np.stack([z,c,-b,-c,z,a,b,-a,z],1).reshape(-1,3,3)


def pack(A,B,sigmas=(4.,2.,.9)):
 F=[]
 y0,x0=np.nonzero(B);pad=30
 x1=max(0,min(x0)-pad);y1=max(0,min(y0)-pad)
 x2=min(A.shape[1],max(x0)+pad);y2=min(A.shape[0],max(y0)+pad)
 A=A[y1:y2,x1:x2];B=B[y1:y2,x1:x2].copy()
 center=np.float32([159.5-x1,119.5-y1])
 for sig in sigmas:
  valid=cv.erode(B.astype(np.uint8),np.ones((5,5),'u1'))
  n=upnorm(A,-1)
  blur=cv.GaussianBlur(n,(0,0),sig)
  blur/=np.linalg.norm(blur,axis=2,keepdims=True)
  dx=cv.Sobel(blur,cv.CV_32F,1,0)/8.
  dy=cv.Sobel(blur,cv.CV_32F,0,1)/8.
  pts=np.column_stack(np.nonzero(valid)[::-1]);count=len(pts)
  pts=pts[::max(1,count//1100)]
  normals=blur[pts[:,1],pts[:,0]]
  F.append((pts-center,normals,np.dstack([blur,dx,dy,valid.astype('f')]),center))
 return F


def reg(f,g,x0=None,iters=10,steps=None):
 # place g into f
 rot=np.eye(3) if x0 is None else x0[0].copy()
 shift=np.zeros(2)if x0 is None else x0[1].copy()
 for ix in (range(len(f))if steps is None else steps):
  p,n,_,_=g[ix]
  _,_,field,center=f[ix]
  for _ in range(iters):
   xyz=p@rot[:,:2].T
   x=xyz[:,:2]+shift+center
   # Bilinear interpolation for all channels in one remap call.
   m=cv.remap(field,x[:,0].astype('f'),x[:,1].astype('f'),cv.INTER_LINEAR).reshape(len(x),-1)
   keep=m[:,9]>.65;frac=np.mean(keep)
   if frac<.12:return rot,shift,10.,float(frac)
   m=m[keep];cur=n[keep]@rot.T
   res=cur-m[:,:3];diff=np.linalg.norm(res,axis=1)
   grad=m[:,3:9].reshape(len(cur),2,3).transpose(0,2,1)
   J=md(cur)-grad@md(xyz[keep])[:,:2]
   mat=np.concatenate([J,-grad],axis=2).reshape(-1,5)
   wgt=1./np.maximum(.05,diff)
   wt=mat.T*np.repeat(wgt,3)
   d=-np.linalg.solve(wt@mat+np.eye(5)*.001,wt@res.ravel())
   rot=R.from_rotvec(d[:3]).as_matrix()@rot;shift+=d[3:]
   if np.linalg.norm(d[:3])<.00025 and np.linalg.norm(d[3:])<.03:break
 return rot,shift,float(np.median(diff)),float(frac)


def estimate(a,b,knots,sigmas=(4.,2.,.9),chain=True,init=None,log=True,bidir=False):
 ff=[pack(c,m,sigmas)for c,m in zip(a,b)]
 rec=[];N=len(a)
 if not init:
  rs=[np.eye(3)];ts=[np.zeros(2)]
  for k in range(1,N):
   r,t,e,f=reg(ff[k-1],ff[k])
   if chain:rec.append((k-1,k,r,e,f))
   rs.append(rs[-1]@r);ts.append(ts[-1]+rs[-2][:2,:2]@t)
 else:rs,ts=init
 for j in range(N):
  for i in knots:
   if i==j:continue
   x0=rs[i].T@rs[j],rs[i][:2,:2].T@(ts[j]-ts[i])
   r,t,e,f=reg(ff[i],ff[j],x0)
   rec.append((i,j,r,e,f))
   if bidir:
    x1=r.T,-r[:2,:2].T@t
    r1,t1,e1,f1=reg(ff[j],ff[i],x1)
    rec.append((j,i,r1,e1,f1))
 return rec,np.asarray(rs),np.asarray(ts)


def relax(rec,seed,anchors,weight=1,rounds=8,vs=.042,huber=4.,ov=1.2):
 first=np.array([p[0]for p in rec]);second=np.array([p[1]for p in rec])
 edges=np.stack([p[2]for p in rec]);e=np.array([p[3]for p in rec]);f=np.array([p[4]for p in rec])
 M=len(seed);S=np.eye(M)[second]-np.eye(M)[first]
 # linearize a left correction in global coordinates
 base=np.exp(-e/vs)*np.maximum(.05,f)**ov
 base[abs(first-second)==1]*=weight
 current=seed.copy()
 free=np.array([i for i in range(M) if i not in anchors])
 Sf=S[:,free]
 for i,v in anchors.items():current[i]=v
 for step in range(rounds):
  diff=R.from_matrix(current[first]@edges@current[second].transpose(0,2,1)).as_rotvec()
  norm=np.linalg.norm(diff,axis=1)*180/np.pi
  weights=base/(1+np.power(norm/(huber*(2 if step<3 else 1)),2))
  W=Sf.T*weights
  stepvec=np.linalg.solve(W@Sf+np.eye(len(free))*.000001,W@diff)
  current[free]=R.from_rotvec(stepvec).as_matrix()@current[free]
 return current



import itertools
def slopes(im,b,labels,degree=4,ridge=.2,side=20):
 y,x=np.mgrid[-1:1:240j,-1:1:320j]
 xy=np.stack([x,y],2).astype('f')
 tile=np.ones((side*2+1,side*2+1),'uint8')
 terms=[p for k in range(1,degree+1)for p in itertools.combinations_with_replacement(range(5),k)]
 def X(i):
  m=cv.dilate(b[i].astype('uint8'),tile)>0
  rgb=(im[i][m].astype('f')-128.)/60.
  p=np.column_stack((rgb,xy[m]))
  def product(s):
   r=p[:,s[0]]
   for j in s[1:]:r=r*p[:,j]
   return r
  return m,np.column_stack([np.ones(len(rgb))]+[product(s)for s in terms]).astype('f')
 Xs=[];ys=[]
 for k,v in labels.items():
  h,z=X(k);Xs.append(z);ys.append(v[h])
 xx=np.vstack(Xs).astype(float);yy=np.vstack(ys).astype(float)
 beta=np.linalg.solve(xx.T@xx+ridge*np.eye(xx.shape[1]),xx.T@yy).astype('f')
 a=np.zeros((*b.shape,2),'f')
 for i in range(len(a)):
  m,z=X(i)
  a[i][m]=np.clip(z@beta,-1.3,1.3)
 return a


def read_run(root, trial, noise=0, seed=223, degree=4):
    calib = root/'calibration'
    phases = sorted(calib.glob('T*.png'))
    group = sorted((root/trial).glob('T*.png'))
    images = np.stack([cv.imread(str(p)) for p in phases + group])
    masks = np.stack([cv.imread(str(p.with_name('M'+p.name[1:])), 0)
                      for p in phases + group]) > 127
    if noise:
        rng = np.random.default_rng(seed)
        images = np.clip(images + np.rint(rng.normal(size=images.shape)*noise),
                         0, 255).astype(np.uint8)
    ref = {}
    for j, p in enumerate(phases):
        pic = cv.imread(str(p.with_name('S'+p.name[1:])), cv.IMREAD_UNCHANGED)
        ref[j] = (pic[:, :, [2, 1]].astype('f') - 32768.) / 16384.
    gradients = slopes(images, masks, ref, side=12, degree=degree)
    return gradients[len(phases):], masks[len(phases):]


def recover(root, trial, knots=6, weight=1., sigmas=(4., 2., .9), **options):
    a, b = read_run(root, trial, **options)
    # Keyframes only provide overlapping patches. Their orientations are unknown.
    knots = np.linspace(0, len(a)-1, knots).round().astype(int)
    pairs, guess, _ = estimate(a, b, knots, sigmas=sigmas, bidir=True)
    mats = relax(pairs, guess, {0: np.eye(3)}, weight=weight)
    rot = R.from_matrix(mats).as_rotvec(degrees=True)
    return {f'{trial}{i:03d}': v.round(7).tolist() for i, v in enumerate(rot) if i}


def solve(root):
    cv.setNumThreads(1)
    answer = {}
    for trial in 'ABCDEF':
        answer.update(recover(root, trial))
    return answer


if __name__ == '__main__':
    root = Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    (root / 'answer.json').write_text(json.dumps(solve(root)) + '\n', encoding='utf-8')
