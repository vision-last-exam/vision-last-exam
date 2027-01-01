import numpy as np
from scipy.ndimage import gaussian_filter, distance_transform_edt
from scipy.optimize import least_squares, nnls
from scipy.integrate import cumulative_trapezoid
from scipy import sparse
from scipy.sparse.linalg import spsolve
from numpy.polynomial.polynomial import polyval
from pathlib import Path
import os,json
from PIL import Image
D=Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace')); rr=np.arange(1,69)*.014/139; zz=np.arange(285)*.02231/285; dr=rr[1]-rr[0]; dz=zz[1]-zz[0]
R,Z=np.meshgrid(rr,zz,indexing='ij')
def velocity(name):return np.asarray(Image.open(D/name),dtype=float)*.5/65535-.25
u=velocity('radial.png');w=velocity('axial.png');m=np.asarray(Image.open(D/'lumen.png'))
UR=(u[71:139,:]-u[69:1:-1,:])/2
UZ=(w[71:139,:]+w[69:1:-1,:])/2
M=m[71:139,:]>127
rho=1099.3
gammas=np.array([50,75,125,175]); rows=[]
for sm in [2,3,4]:
 U=gaussian_filter(UR,sm); W=gaussian_filter(UZ,sm)
 # reconstruct stream function using both components with conservative numerical derivatives
 # weighted least squares on measured r-weighted flux; fix streamfunction gauge / axis.
 nr,nz=R.shape
 e_r=sparse.diags([-np.ones(nr-1),np.ones(nr-1)],[-1,1],shape=(nr,nr))/(2*dr)
 e_z=sparse.diags([-np.ones(nz-1),np.ones(nz-1)],[-1,1],shape=(nz,nz))/(2*dz)
 e_r=e_r.tolil();e_z=e_z.tolil()
 e_r[0,0]=-1/dr;e_r[0,1]=1/dr;e_r[-1,-2]=-1/dr;e_r[-1,-1]=1/dr
 e_z[0,0]=-1/dz;e_z[0,1]=1/dz;e_z[-1,-2]=-1/dz;e_z[-1,-1]=1/dz
 Dx=sparse.kron(e_r.tocsr(),sparse.eye(nz),format='csr');Dy=sparse.kron(sparse.eye(nr),e_z.tocsr(),format='csr')
 # soft weight outside the region of interest; axis gauge from integrated W at first line
 wt=sparse.diags((np.where(M,1,.01)/np.maximum(R/dr,1)**2).ravel())
 Ax=Dx.T@wt@Dx+Dy.T@wt@Dy
 G0=sparse.diags(np.r_[np.ones(nz)*1e4,np.zeros((nr-1)*nz)])
 rhs=Dx.T@wt@(R*W).ravel()-Dy.T@wt@(R*U).ravel()+G0@np.tile((.5*rr[0]**2*W[0,:]),nr)
 # regularized solve; second differences suppressed by original gaussian filtering
 psi=spsolve((Ax+G0+sparse.eye(nr*nz)*1e-7).tocsc(),rhs)
 U=(-Dy@psi).reshape(R.shape)/R;W=(Dx@psi).reshape(R.shape)/R
 print('div proj',sm,np.std((np.gradient(U,dr,axis=0)+U/R+np.gradient(W,dz,axis=1))[M]))
 # use ordinary gradient after smoothing. axisymmetry may be rounded mesh, skip boundaries.
 U_r,U_z=np.gradient(U,dr,dz); W_r,W_z=np.gradient(W,dr,dz); U_t=U/R; E=(U_z+W_r)/2
 G=np.sqrt(2*(U_r**2+U_t**2+W_z**2+2*E**2));
 d=distance_transform_edt(M,sampling=(dr,dz));
 # generate smooth compact stream test psi=(1-r^2)^4(1-z^2)^4, analytic derivatives
 for scale in [0.0009,0.0012,0.0016]:
  # support in radial and axial dims; choose dense fixed mesh of centers
  AA=[]; BB=[]; GG=[]; centres=[]
  p=np.polynomial.Polynomial([1,0,-1])**4
  def phi(x):
   return np.where(np.abs(x)<1,p(x),0),np.where(np.abs(x)<1,p.deriv(1)(x)/scale,0),np.where(np.abs(x)<1,p.deriv(2)(x)/scale**2,0)
  for ir in range(5,63,4):
   for iz in range(5,280,7):
    if rr[ir]<scale*1.2 or zz[iz]<scale or zz[-1]-zz[iz]<scale or d[ir,iz]<np.sqrt(2)*scale+3*sm*dr: continue
    rridx=np.where(abs(rr-rr[ir])<scale)[0]; zzidx=np.where(abs(zz-zz[iz])<scale)[0]; ix=np.ix_(rridx,zzidx)
    Rr=R[ix]; P,P1,P2=map(lambda x:x[:,None],phi((rr[rridx]-rr[ir])/scale)); Q,Q1,Q2=map(lambda x:x[None,:],phi((zz[zzidx]-zz[iz])/scale));
    # v_r=-psi_z/r; v_z=psi_r/r
    vr=-P*Q1/Rr; vz=P1*Q/Rr
    vr_r=-P1*Q1/Rr+P*Q1/Rr**2; vr_z=-P*Q2/Rr; vz_r=P2*Q/Rr-P1*Q/Rr**2; vz_z=P1*Q1/Rr; vt=vr/Rr
    a=2*Rr*(U_r[ix]*vr_r+U_t[ix]*vt+W_z[ix]*vz_z+E[ix]*(vr_z+vz_r)); b=rho*np.sum(Rr*(U[ix]**2*vr_r+U[ix]*W[ix]*(vr_z+vz_r)+W[ix]**2*vz_z));
    # train on physical regions with appreciable shear and velocity
    if np.max(G[ix])<10 or np.max(np.abs(W[ix]))<.025:continue
    # normalization based on tensor test norm, not true rheology
    norm=np.sqrt(np.sum(Rr*(vr_r**2+vr_z**2+vz_r**2+vz_z**2+vt**2)))
    AA.append((a/norm).ravel());BB.append(b/norm);GG.append(G[ix].ravel());centres.append((ir,iz))
  if len(AA)<20:continue
  # use binning to accelerate viscosity integrations
  bins=np.geomspace(.05,1000,400); ctr=np.sqrt(bins[1:]*bins[:-1]);A=np.zeros((len(AA),len(ctr)))
  for k,(a,g) in enumerate(zip(AA,GG)):
   A[k]=np.bincount(np.clip(np.searchsorted(bins,g)-1,0,len(ctr)-1),weights=a,minlength=len(ctr))
  B=np.array(BB); 
  def mu(p,x): return p[0]+p[1]*(1+(p[2]*x)**2)**((p[3]-1)/2)
  def fun(p): return A@mu(np.exp(p[:3]).tolist()+[p[3]],ctr)-B
  opt=least_squares(fun,[np.log(.005),np.log(.1),np.log(3),.6],bounds=([np.log(.0001),np.log(.001),np.log(.01),.05],[np.log(.05),np.log(1.),np.log(50),1.0]),max_nfev=150)
  pp=np.exp(opt.x[:3]).tolist()+[opt.x[3]]
  pred=mu(pp,gammas)*1000; residual=float(np.linalg.norm(fun(opt.x))/np.linalg.norm(B))
  constant=nnls(A.sum(axis=1)[:,None],B)[0][0]; const_res=float(np.linalg.norm(A.sum(axis=1)*constant-B)/np.linalg.norm(B))
  # contiguous axial holdout blocks; avoid neighboring/overlapping windows between train and test
  centres=np.array(centres); block_mm=3.2; z_mm=zz[centres[:,1]]*1e3; cv=[]
  for k in range(0,7):
   test=(z_mm>=k*block_mm)&(z_mm<(k+1)*block_mm)
   # leave an axial buffer of two supports around the held-out interval
   train=((z_mm<k*block_mm-2*scale*1e3)|(z_mm>=(k+1)*block_mm+2*scale*1e3))
   if train.sum()<15 or test.sum()<4:continue
   opt2=least_squares(lambda p:A[train]@mu(np.exp(p[:3]).tolist()+[p[3]],ctr)-B[train],[np.log(.005),np.log(.1),np.log(3),.6],bounds=([np.log(.0001),np.log(.001),np.log(.01),.05],[np.log(.05),np.log(1.),np.log(50),1.0]),max_nfev=150)
   pred2=mu(np.exp(opt2.x[:3]).tolist()+[opt2.x[3]],ctr);c2=nnls(A[train].sum(axis=1)[:,None],B[train])[0][0]
   cv.append(dict(block=k,train=int(train.sum()),test=int(test.sum()),variable=float(np.linalg.norm(A[test]@pred2-B[test])/np.linalg.norm(B[test])),constant=float(np.linalg.norm(A[test].sum(axis=1)*c2-B[test])/np.linalg.norm(B[test]))))
  rows.append(dict(smooth=sm,support_mm=scale*1000,tests=len(AA),pred=pred.tolist(),normalized_residual=residual,constant_residual=const_res,params=pp,heldout=cv))
  print(sm,scale,len(AA),np.round(pred,3),'residual',round(residual,4),'constant',round(const_res,4),flush=True)
median=np.median([r['pred'] for r in rows],axis=0)
print('MEDIAN',median)
(D/'answer.json').write_text(json.dumps({'viscosity_mpa_s':{str(g):float(v) for g,v in zip(gammas,median)}},indent=2)+'\n')
if os.environ.get('VLE_AUDIT_FILE'):Path(os.environ['VLE_AUDIT_FILE']).write_text(json.dumps(rows,indent=2)+'\n')
