"""Image/mesh-only global depth registration. This file reads exactly the public assets."""
import numpy as np,json,sys,time,math,itertools
from pathlib import Path
from PIL import Image
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation
from scipy.ndimage import binary_erosion,binary_closing,binary_fill_holes,binary_dilation,distance_transform_edt
from scipy.optimize import minimize,least_squares
def ply(p):
 b=p.read_bytes();e=b.index(b'end_header\n')+11;h=b[:e].decode().splitlines()
 n=int(next(x.split()[-1] for x in h if x.startswith('element vertex')))
 nf=int(next(x.split()[-1] for x in h if x.startswith('element face')))
 v=np.frombuffer(b,dtype='<f4',offset=e,count=3*n).reshape(-1,3).astype('f8')
 ff=np.frombuffer(b,dtype=np.dtype([('n','u1'),('i','<i4',(3,))]),offset=e+12*n,count=nf)
 assert np.all(ff['n']==3);f=ff['i']
 return v,f
def mesh_sample(v,f,n=60000):
 rng=np.random.default_rng(7401);tri=v[f]
 a=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);w=np.linalg.norm(a,axis=1)
 k=rng.choice(len(tri),n,p=w/w.sum())
 a=rng.random((n,2));a[a.sum(axis=1)>1]=1-a[a.sum(axis=1)>1]
 return tri[k,0]+(tri[k,1]-tri[k,0])*a[:,0,None]+(tri[k,2]-tri[k,0])*a[:,1,None]
def voxel(p,sz):
 _,i=np.unique(np.round(p/sz).astype('i4'),axis=0,return_index=True);return p[i]
def rotgrid(n=72,nroll=8):
 for i in range(n):
  z=1-2*(i+.5)/n;r=(1-z*z)**.5;phi=math.pi*(3-math.sqrt(5))*i
  d=np.array([r*math.cos(phi),r*math.sin(phi),z])
  x=np.cross([0,0,1],d);x/=np.linalg.norm(x);y=np.cross(d,x)
  B=np.stack([x,y,d],axis=1)
  for a in np.arange(nroll)*2*np.pi/nroll:
   yield B@Rotation.from_rotvec([0,0,a]).as_matrix()
