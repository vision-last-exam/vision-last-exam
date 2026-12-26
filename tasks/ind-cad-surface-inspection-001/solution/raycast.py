import numpy as np
class Mesh:
 def __init__(self,V,F):
    T=V[F];self.a=T[:,0];self.e1=T[:,1]-T[:,0];self.e2=T[:,2]-T[:,0]
 def hit(self,R,t,K,uv):
    # ray parameter equals source camera optical-axis depth
    q=np.linalg.solve(K,np.array([*uv,1.]));q=q/q[2];d=R.T@q;o=-R.T@t
    p=np.cross(d,self.e2);det=np.einsum('ij,ij->i',self.e1,p)
    valid=np.abs(det)>1e-10;inv=np.divide(1.,det,out=np.zeros_like(det),where=valid)
    s=o-self.a;u=np.einsum('ij,ij->i',s,p)*inv
    vvec=np.cross(s,self.e1);v=vvec@d*inv;z=np.einsum('ij,ij->i',self.e2,vvec)*inv
    good=valid&(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(z>0)
    if not good.any():return None
    k=np.argmin(np.where(good,z,np.inf));return float(z[k]),o+z[k]*d
def pose(p):return np.array(p['R']).reshape(3,3),np.array(p['t'])
def query(mesh,poses,K,u,v,uv):
 R,t=pose(poses[u]);S,w=pose(poses[v])
 h=mesh.hit(R,t,K[u],uv)
 if h is None:return None
 z,X=h;Y=S@X+w
 if Y[2]<=0:return None
 xy=K[v]@Y;pix=xy[:2]/xy[2]
 h2=mesh.hit(S,w,K[v],pix)
 if h2 is None:return None
 gap=float(Y[2]-h2[0])
 return {'object_xyz':X.tolist(),'depth_mm':z,'target_uv':pix.tolist(),'visibility':'occluded' if gap>5 else 'visible'},gap,h2[0]
