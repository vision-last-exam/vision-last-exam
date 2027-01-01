"""Video-input-only ground-plane odometry feasibility experiment.
No GT/source imports. Calibration is an explicitly unprovided assumption.
"""
import argparse,json
from pathlib import Path
import cv2,numpy as np
try:
 from scipy.spatial import cKDTree
except ImportError:
 class cKDTree:
  def __init__(self,x): self.x=x
  def query(self,y):
   d=np.sqrt(((y[:,None,:]-self.x[None,:,:])**2).sum(2));return d.min(1),d.argmin(1)
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--frames',type=Path,required=True);p.add_argument('--assets',type=Path,required=True);p.add_argument('--hz',type=int,default=1);p.add_argument('--tag',default='');a=p.parse_args()
cv2.setRNGSeed(20261228)
# Extract correspondences once; all configurations use identical image evidence.
pairs=[]
for start,end in [(1*a.hz,61*a.hz-1),(62*a.hz,122*a.hz-1),(123*a.hz,183*a.hz-1)]:
 seq=[]
 for t in range(start,end):
  im0=cv2.imread(str(a.frames/f'f_{t}.jpg'),0); im1=cv2.imread(str(a.frames/f'f_{t+1}.jpg'),0)
  h,w=im0.shape
  mask=np.zeros_like(im0);mask[int(h*.56):int(h*.85),int(w*.08):int(w*.92)]=255
  sift=cv2.SIFT_create(nfeatures=2500,contrastThreshold=.015)
  k0,d0=sift.detectAndCompute(im0,mask);k1,d1=sift.detectAndCompute(im1,mask)
  good=[]
  if d0 is not None and d1 is not None:
   for m in cv2.BFMatcher().knnMatch(d0,d1,k=2):
    if len(m)==2 and m[0].distance<.75*m[1].distance:good.append(m[0])
  x=np.array([k0[m.queryIdx].pt for m in good],dtype=float).reshape(-1,2)
  y=np.array([k1[m.trainIdx].pt for m in good],dtype=float).reshape(-1,2)
  seq.append((t,x,y))
 pairs.append(seq)
np.savez(ROOT/f'{a.tag}correspondences.npz',**{f'{i}_{t}':np.stack([x,y]) for i,seq in enumerate(pairs) for t,x,y in seq})
def ground(x,f,hy):
 z=f/np.maximum(x[:,1]-hy,1);return np.stack([(x[:,0]-w/2)*z/f,z],1)
def fit(x,y):
 # Similarity RANSAC; disallow scale drift by projecting linear part onto SO(2).
 if len(x)<5:return None
 M,inl=cv2.estimateAffinePartial2D(x,y,method=cv2.RANSAC,ransacReprojThreshold=.12,maxIters=2000,confidence=.99)
 if M is None or inl.sum()<5:return None
 ix=inl.ravel()>0;xx=x[ix];yy=y[ix]
 U,S,V=np.linalg.svd((xx-xx.mean(0)).T@(yy-yy.mean(0)));R=V.T@U.T
 if np.linalg.det(R)<0:return None
 tr=yy.mean(0)-R@xx.mean(0)
 residual=np.linalg.norm(xx@R.T+tr-yy,axis=1)
 return R,tr,int(ix.sum()),float(np.median(residual))
def resample(x,n=100):
 d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(x,axis=0),axis=1))];u=np.linspace(0,d[-1],n)
 q=np.array([np.interp(u,d,x[:,j]) for j in range(2)]).T;q-=q.mean(0);return q/max(np.sqrt((q*q).sum(1).mean()),1e-8)
clouds=[]
for i in range(1,9):
 im=cv2.imread(str(a.assets/f'map_{i:02}.png'),0);ys,xs=np.where(im<128);q=np.stack([xs,-ys],1).astype(float);q=q[::max(1,len(q)//240)];q-=q.mean(0);q/=np.sqrt((q*q).sum(1).mean());clouds.append(q)
def scores(path):
 q=resample(path);out=[]
 for cloud in clouds:
  tree=cKDTree(cloud);best=1e9
  for deg in range(0,360,4):
   th=np.deg2rad(deg);R=np.array([[np.cos(th),-np.sin(th)],[np.sin(th),np.cos(th)]]);v=q@R.T
   score=.5*(tree.query(v)[0].mean()+cKDTree(v).query(cloud)[0].mean());best=min(best,float(score))
  out.append(best)
 return out
results=[]
for ff in [1.1]:
 for hh in [.40,.44,.48]:
  for drive,seq in enumerate(pairs,1):
   pos=np.zeros(2);orient=np.eye(2);path=[pos.copy()];valid=0;details=[]
   for t,x,y in seq:
    model=fit(ground(x,w*ff,h*hh),ground(y,w*ff,h*hh))
    if model is None:details.append({'t':t,'matches':len(x),'valid':False});path.append(pos.copy());continue
    R,tr,n,res=model
    angle=np.arctan2(R[1,0],R[0,0]);delta=-R.T@tr
    # Ground q=(right,forward) uses the same orientation as map world coordinates.
    if np.linalg.norm(delta)>15 or abs(angle)>1:details.append({'t':t,'valid':False,'rejected':True});path.append(pos.copy());continue
    pos=pos+orient@delta;orient=orient@R.T;path.append(pos.copy());valid+=1
    details.append({'t':t,'valid':True,'inliers':n,'residual':res,'angle':float(angle),'distance':float(np.linalg.norm(delta))})
   path=np.array(path)
   sc=scores(path);order=np.argsort(sc);results.append({'drive':drive,'focal_width':ff,'horizon_height':hh,'valid_pairs':valid,'total_pairs':len(seq),'scores':sc,'winner':int(order[0]+1),'margin':float(sc[order[1]]-sc[order[0]]),'path':path.tolist(),'pairs':details})
   (ROOT/f'{a.tag}results.json').write_text(json.dumps(results,indent=2))
   print(drive,ff,hh,valid,int(order[0]+1),round(sc[order[0]],4),flush=True)
(ROOT/f'{a.tag}results.json').write_text(json.dumps(results,indent=2))
