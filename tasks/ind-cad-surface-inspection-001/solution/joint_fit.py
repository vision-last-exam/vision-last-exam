import numpy as np,cv2,json,sys,time,math
from pathlib import Path
from PIL import Image
from scipy.optimize import minimize
from scipy.spatial.transform import Rotation
from scipy.ndimage import distance_transform_edt
from geometry import ply,mesh_sample,rotgrid
def camera(d,K):
 mask=np.array(Image.open(d/'mask.png'))>0;rgb=np.array(Image.open(d/'rgb.png').convert('RGB'));H,W=mask.shape
 y,x=np.where(mask);lo=np.array([x.min(),y.min()]);hi=np.array([x.max(),y.max()]);cen=(lo+hi)/2;dim=hi-lo+1
 obs=cv2.Canny(cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),30,90)>0
 obs &= cv2.erode(mask.astype('uint8'),np.ones((3,3),np.uint8))>0
 dt=np.minimum(distance_transform_edt(~obs),6);kr=np.ones((3,3),np.uint8)
 def score(R,t,pts):
  q=pts@R.T+t
  u=np.rint(K[0,0]*q[:,0]/q[:,2]+K[0,2]).astype(int);v=np.rint(K[1,1]*q[:,1]/q[:,2]+K[1,2]).astype(int)
  ok=(u>=0)&(u<W)&(v>=0)&(v<H)
  buf=np.full(H*W,np.inf);np.minimum.at(buf,v[ok]*W+u[ok],q[ok,2]);bf=buf.reshape(H,W)
  sm=np.isfinite(bf).astype('uint8');sm=cv2.morphologyEx(sm,cv2.MORPH_CLOSE,kr)|sm
  iou=(sm.astype(bool)&mask).sum()/max(1,(sm.astype(bool)|mask).sum())
  return 1-iou+2*(1-ok.mean())
 return score,cen,dim
def solve(d1,d2,K1,K2,A,b):
 V,F=ply(d1/'model.ply');M=mesh_sample(V,F,60000);coarse=M[::3]
 s1,cen,dim=camera(d1,K1);s2,_,_=camera(d2,K2)
 def loss(R,t,M):return s1(R,t,M)+s2(A@R,A@t+b,M)
 sols=[]
 for R in rotgrid(110,10):
  Q=V@R.T;ql=Q.min(0);qh=Q.max(0)
  z=(K1[0,0]*(qh[0]-ql[0])/dim[0]+K1[1,1]*(qh[1]-ql[1])/dim[1])/2
  t=np.array([(cen[0]-K1[0,2])*z/K1[0,0],(cen[1]-K1[1,2])*z/K1[1,1],z])-(ql+qh)/2
  # two-view position from triangulation of mask centers, approximate only
  sols.append((loss(R,t,coarse),R,t))
 sols.sort(key=lambda q:q[0]);uniq=[]
 for s,R,t in sols:
  if any(np.linalg.norm(R-X)<.32 for _,X,_ in uniq):continue
  uniq.append((s,R,t))
  if len(uniq)==24:break
 best=[]
 for _,R,t in uniq:
  def fn(p):return loss(Rotation.from_rotvec(p[:3]*.12).as_matrix()@R,t+p[3:]*np.array([8.,8.,35.]),M)
  res=minimize(fn,np.zeros(6),method='Powell',bounds=[(-2.3,2.3)]*6,options={'maxiter':9,'xtol':.025,'ftol':.003})
  S=Rotation.from_rotvec(res.x[:3]*.12).as_matrix()@R;u=t+res.x[3:]*np.array([8.,8.,35.])
  best.append((res.fun,S,u))
 best.sort(key=lambda q:q[0]);s,R,t=best[0]
 return {'R':R.reshape(-1).tolist(),'t':t.tolist()},{'R':(A@R).reshape(-1).tolist(),'t':(A@t+b).tolist()}, [float(q[0]) for q in best[:8]]
if __name__=='__main__':
 cv2.setNumThreads(1)
 root=Path(sys.argv[1]);cal=json.load(open(root/'calibration.json'));rig=json.load(open(root/'rig.json'));out={}
 for k,(u,v) in {'H01':('P01','P02'),'H02':('P04','P05')}.items():
  st=time.monotonic();r=rig[k];A=np.array(r['R']).reshape(3,3);b=np.array(r['t']);K1=np.array(cal[u]['camera_K']);K2=np.array(cal[v]['camera_K'])
  out[u],out[v],scores=solve(root/u,root/v,K1,K2,A,b)
  print(k,scores,'seconds',time.monotonic()-st,flush=True);Path(sys.argv[2]).write_text(json.dumps(out,indent=2))
