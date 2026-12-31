"""Blind local fit from a limited-angle tilt series. Requires NumPy, SciPy, Pillow."""
from pathlib import Path
import itertools
import json
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates, maximum_filter
from scipy.spatial import cKDTree


from scipy.ndimage import affine_transform
from scipy.sparse import coo_matrix


def read(folder):
    angles=np.loadtxt(folder/"angles.csv",skiprows=1)
    rot=np.loadtxt(folder/"frame.csv",delimiter=",")
    raw=[np.asarray(Image.open(folder/f"view_{i+1:02}.png"),np.float32) for i in range(len(angles))]
    return np.stack(raw,axis=2)*310.,np.deg2rad(angles),rot


def inverse(views,ang,steps):
 # Detector row and depth form the plane of rotation.
 n=views.shape[0]
 q=np.arange(n)-n//2
 x,z=np.meshgrid(q,q,indexing='ij')
 ij=np.flatnonzero(np.hypot(x,z)<.49*n)
 x,z=x.flat[ij],z.flat[ij]
 rows=[];cols=[];vals=[]
 for k,a in enumerate(ang):
  u=np.cos(a)*x-np.sin(a)*z+n//2
  lo=np.floor(u).astype(int);e=u-lo
  rows+=list([lo+k*n,lo+k*n+1]);cols+=2*[np.arange(len(ij))]
  vals+=[1-e,e]
 M=coo_matrix((np.concatenate(vals).astype('float32'),(np.concatenate(rows),np.concatenate(cols))),shape=(n*len(ang),len(ij))).tocsr()
 Mt=M.T.tocsr()
 b=views.transpose(2,0,1).reshape(len(ang)*n,n).astype('float32').copy(order='C')
 norm=np.maximum(np.asarray(M.sum(1)),3)*len(ang)
 v=np.zeros((len(ij),n),np.float32)
 old=v
 for iter in range(1,max(steps)+1):
  new=(v+Mt@((b-M@v)/norm)).clip(min=0)
  v=new+(new-old)*((iter-1.)/(iter+2.))
  old=new
  if iter in steps:
   out=np.zeros((n*n,n),np.float32)
   out[ij]=new
   yield iter,out.reshape((n,)*3).transpose(0,2,1)



def reconstruct(folder,counts):
    scans,angles,axes=read(folder)
    for number,lab in inverse(scans,angles,counts):
        offset=150.-axes@np.full(3,149.75)
        field=affine_transform(lab,axes*1.5,offset=offset,output_shape=(200,)*3,order=3)
        yield number,field*.2


def detect(raw,sigma):
    # Interpolate maxima of a 3-D local Gaussian by quadratic regression
    # on the logs of a 3 x 3 x 3 neighborhood.
    image=gaussian_filter(raw,sigma)
    y=np.argwhere((image==maximum_filter(image,3))&(image>30))
    y=y[((y>1)&(y<len(raw)-2)).all(1)]
    d=np.array(list(itertools.product((-1,0,1),repeat=3)))
    samples=raw[tuple((y[:,None]+d).transpose(2,0,1))].clip(min=1)
    g=np.column_stack((np.ones(27),d,d**2,d[:,0]*d[:,1],d[:,0]*d[:,2],d[:,1]*d[:,2]))
    co=np.log(samples)@np.linalg.pinv(g).T
    mat=np.zeros((len(y),3,3))
    for j in range(3):
        mat[:,j,j]=co[:,4+j]*2
    for j,(r,s) in enumerate(((0,1),(0,2),(1,2))):
        mat[:,r,s]=mat[:,s,r]=co[:,j+7]
    delta=-np.einsum("ijk,ik->ij",np.linalg.pinv(mat),co[:,1:4])
    height=co[:,0]+np.sum(co[:,1:4]*delta,axis=1)*.5
    ok=(np.linalg.norm(delta,axis=1)<1.15)&(np.linalg.eigvalsh(mat)[:,-1]<0)
    return (y+delta)[ok],np.exp(height[ok])


def assignment(raw,p,peak,offset):
    smooth=map_coordinates(gaussian_filter(raw,2.),p.T,order=1)
    # Neighborhood mean and peak height distinguish Pt from Pd.
    level=.65*smooth+.35*peak*.4
    ok=(smooth>18)&np.isfinite(level)&(level<150)
    q=np.percentile(level[ok],[25,75])
    for _ in range(15):
        split=level[ok]>q.mean()
        q=np.array([level[ok][split==val].mean() for val in (0,1)])
    pt=level>q.mean()+offset
    # Exclude scattered exterior Pd, keeping the compact core and Pt network.
    tree=cKDTree(p[ok & pt])
    dlo=tree.query(p,k=1)[0]
    radius=np.linalg.norm(p-p[ok].mean(0),axis=1)
    inside=(radius<np.median(radius[pt&ok]))
    keep=ok & (pt | (inside & ((dlo>2.) | (radius<50))))
    return pt,keep


def estimate(raw,sigma=.50,offset=0.,gate=.69):
    p,peak=detect(raw,sigma)
    pt,keep=assignment(raw,p,peak,offset)
    pos=p[keep]*.5295
    shell=pt[keep]
    # FCC nearest neighbors in conventional cubic coordinates.
    f=np.array([u for u in itertools.product((-1,0,1),repeat=3) if np.dot(u,u)==2])*.5
    dist,nb=cKDTree(pos).query(pos[:,None,:]+3.90*f)
    live=dist<gate
    w=np.column_stack((np.ones(len(pos)),live))
    y=np.concatenate((pos[:,None,:],pos[nb]),axis=1)
    x=np.vstack((np.zeros(3),f))
    centered=x[None]-(w@x/w.sum(1,keepdims=True))[:,None]
    M=np.einsum("ni,nij,nik->njk",w,centered,y)
    valid=(w.sum(1)>=7)&(np.linalg.det(M)>0)
    local=np.linalg.svd(M,compute_uv=False).sum(1)/np.einsum("ni,nij,nij->n",w,centered,centered).clip(.1)
    means={}
    detail={}
    for label,mask in (("Pd",~shell),("Pt",shell)):
        z=local[mask&valid]
        means[label]=float(z.mean())
        detail[label]=[len(z),round(float(z.std()),4)]
    return means,detail


def study(folder,counts=(8,12,16,20,24,28),verbose=False):
    candidates=[]
    for j,raw in reconstruct(folder,counts):
        out,detail=estimate(raw)
        assigned=sum(entry[0] for entry in detail.values())
        if verbose:
            print(j,assigned,detail,{k:round(v,6) for k,v in out.items()},flush=True)
        candidates.append((assigned,j,out))
    return max(candidates)


if __name__=="__main__":
    root=Path(sys.argv[1])
    count,j,result=study(root)
    print(count,j,result)
    if "--write" in sys.argv:
        (root/"answer.json").write_text(json.dumps(result)+"\n")
