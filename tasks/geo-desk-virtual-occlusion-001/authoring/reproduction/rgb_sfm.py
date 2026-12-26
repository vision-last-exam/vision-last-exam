import numpy as np,cv2
from itertools import combinations
cv2.setNumThreads(1);cv2.setRNGSeed(502)
def features(im):return cv2.SIFT_create(nfeatures=8000,contrastThreshold=.012).detectAndCompute(cv2.cvtColor(im,cv2.COLOR_RGB2GRAY),None)
def norm(p,K,D):return cv2.undistortPoints(np.asarray(p,dtype=float).reshape(-1,1,2),K,D).reshape(-1,2)
def proj(points,K,D):return cv2.projectPoints(np.asarray(points,dtype=float).reshape(-1,3),np.zeros(3),np.zeros(3),K,D)[0].reshape(-1,2)
def pair(fa,fb,K,D):
 ka,da=fa;kb,db=fb;matcher=cv2.BFMatcher()
 ms=matcher.knnMatch(da,db,k=2);back=matcher.knnMatch(db,da,k=2)
 bg={m.queryIdx:m.trainIdx for m,n in back if m.distance<.8*n.distance}
 good=[m for m,n in ms if m.distance<.8*n.distance and bg.get(m.trainIdx)==m.queryIdx]
 pa=np.array([ka[m.queryIdx].pt for m in good]);pb=np.array([kb[m.trainIdx].pt for m in good]);assert len(pa)>=20
 ra=norm(pa,K,D);rb=norm(pb,K,D);E,mask=cv2.findEssentialMat(ra,rb,np.eye(3),method=cv2.RANSAC,prob=.9999,threshold=1.4/517.)
 best=None
 for e in E.reshape(-1,3,3):
  count,R,t,m=cv2.recoverPose(e,ra,rb,np.eye(3),mask=mask.copy())
  if best is None or count>best[0]:best=(count,R,t.ravel(),m.ravel()!=0)
 count,R,t,m=best;pa,pb,ra,rb=[x[m] for x in (pa,pb,ra,rb)]
 h=cv2.triangulatePoints(np.c_[np.eye(3),np.zeros(3)],np.c_[R,t],ra.T,rb.T).T;X=h[:,:3]/h[:,3:];tracks={}
 for p,q,x in zip(pa,pb,X):
  if x[2]>0 and (R@x+t)[2]>0 and x[2]<100:tracks[tuple(p.tolist())]={'xy':q,'Z':float(x[2])}
 return R,t,tracks
def reconstruct(images,K,D):
 feats={n:features(im) for n,im in images.items()};names=[n for n in images if n!='reference'];pairs={n:pair(feats['reference'],feats[n],K,D) for n in names};eq=[];rhs=[]
 for n,m in combinations(names,2):
  s=set(pairs[n][2])&set(pairs[m][2])
  if len(s)<8:continue
  ratios=np.log([pairs[n][2][k]['Z']/pairs[m][2][k]['Z'] for k in s]);med=np.median(ratios);mad=np.median(abs(ratios-med))
  if mad>.15:continue
  row=np.zeros(len(names));row[names.index(m)]=1;row[names.index(n)]=-1;w=np.sqrt(len(s));eq.append(row*w);rhs.append(med*w)
 row=np.zeros(len(names));row[0]=100;eq.append(row);rhs.append(0);A=np.asarray(eq);b=np.asarray(rhs);assert np.linalg.matrix_rank(A)==len(names)
 logs=np.linalg.lstsq(A,b,rcond=None)[0];transforms={'reference':(np.eye(3),np.zeros(3))}
 for n,log in zip(names,logs):transforms[n]=(pairs[n][0],pairs[n][1]*np.exp(log))
 keys=set.union(*(set(q[2]) for q in pairs.values()));tracks={}
 for k in keys:
  obs={'reference':np.array(k)}
  for n in names:
   if k in pairs[n][2]:obs[n]=pairs[n][2][k]['xy']
  if len(obs)<3:continue
  rows=[]
  for n,q in obs.items():
   R,t=transforms[n];x,y=norm([q],K,D)[0];P=np.c_[R,t];rows += [x*P[2]-P[0],y*P[2]-P[1]]
  _,_,vh=np.linalg.svd(rows);h=vh[-1];X=h[:3]/h[3];err=[]
  for n,q in obs.items():
   R,t=transforms[n];xyz=R@X+t;err.append(1e6 if xyz[2]<=0 else float(np.linalg.norm(proj([xyz],K,D)[0]-q)))
  if max(err)<=6:tracks[k]={'xyz':X,'obs':obs,'reproject_max_error':max(err)}
 return transforms,tracks,{'scale_logs':logs.tolist(),'track_count':len(tracks),'pair_matches':{n:len(pairs[n][2]) for n in names},'scale_constraints':len(eq)-1}
