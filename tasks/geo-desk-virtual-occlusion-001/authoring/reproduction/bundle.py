import numpy as np,cv2
from scipy.optimize import least_squares
from scipy.sparse import lil_matrix
from rgb_sfm import reconstruct,proj
def refine(images,K,D):
 T,tracks,diag=reconstruct(images,K,D);names=list(T);keys=list(tracks);ci0={n:i for i,n in enumerate(names)};pi0={k:i for i,k in enumerate(keys)}
 nc=len(names)-1;np3=len(keys);cam=[]
 for n in names[1:]:
  R,t=T[n];cam.append(np.r_[cv2.Rodrigues(R)[0].ravel(),t])
 X=np.array([tracks[k]['xyz'] for k in keys]);x0=np.r_[np.asarray(cam).ravel(),X.ravel()];obs=[]
 for k,q in tracks.items():
  for n,p in q['obs'].items():obs.append((ci0[n],pi0[k],p))
 ci=np.array([o[0] for o in obs]);pi=np.array([o[1] for o in obs]);uv=np.array([o[2] for o in obs]);nn=len(obs);jac=lil_matrix((2*nn+1,len(x0)),dtype=int)
 for i,(c,p,_) in enumerate(obs):
  if c>0:jac[2*i:2*i+2,6*(c-1):6*c]=1
  jac[2*i:2*i+2,6*nc+3*p:6*nc+3*p+3]=1
 jac[-1,3:6]=1
 def unpack(x):return x[:6*nc].reshape(nc,6),x[6*nc:].reshape(np3,3)
 def fun(x):
  cams,points=unpack(x);pred=np.zeros_like(uv)
  for c in range(nc+1):
   idx=np.where(ci==c)[0];p=points[pi[idx]]
   if c:
    R=cv2.Rodrigues(cams[c-1,:3])[0];p=p@R.T+cams[c-1,3:]
   pred[idx]=proj(p,K,D)
  return np.r_[(pred-uv).ravel(),100*(np.linalg.norm(cams[0,3:])-1.)]
 fit=least_squares(fun,x0,jac_sparsity=jac.tocsr(),loss='soft_l1',f_scale=1.2,max_nfev=150,x_scale='jac',ftol=1e-6)
 cams,points=unpack(fit.x);TT={'reference':(np.eye(3),np.zeros(3))}
 for n,p in zip(names[1:],cams):TT[n]=(cv2.Rodrigues(p[:3])[0],p[3:])
 XX={k:{**tracks[k],'xyz':p} for k,p in zip(keys,points)}
 return TT,XX,{'initial_rmse':float(np.sqrt(np.mean(fun(x0)[:-1]**2))),'final_rmse':float(np.sqrt(np.mean(fun(fit.x)[:-1]**2))),'nfev':fit.nfev,'tracks':len(keys)}
