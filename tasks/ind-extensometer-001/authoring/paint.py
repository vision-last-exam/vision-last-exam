import numpy as np,ctypes as c,glob
from PIL import Image
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter
from pathlib import Path
draw=c.CDLL('./draw.dylib').render
draw.argtypes=[c.c_int,c.c_void_p,c.c_int,c.c_void_p,c.c_void_p,c.c_void_p,c.c_int]
def load(p):
 global data
 data={}
 for f in glob.glob(p+'*.npz'):
  a=np.load(f);data[int(f[len(p):-4])]=a['v'][a['f']]
def render(parts,angles,n=1024):
 R=Rotation.from_euler('xyz',angles,degrees=True).as_matrix()
 V=np.concatenate([data[i] for i in parts]).reshape(-1,3)@R.T
 lo,hi=V.min(0),V.max(0);sc=.91*n/(hi-lo)[:2].max()
 z=np.full((n,n),-1e5,np.float32);ids=np.zeros_like(z,'u1');L=np.zeros_like(z)
 for i in parts:
  tr=np.ascontiguousarray((data[i]@R.T-(lo+hi)/2)*sc+n/2,dtype='d')
  draw(len(tr),tr.ctypes.data,n,z.ctypes.data,ids.ctypes.data,L.ctypes.data,i+1)
 ao=np.zeros_like(L)
 for d in (2,6,15,29):
  for a,b in [(d,0),(-d,0),(0,d),(0,-d),(d,d),(-d,-d),(-d,d),(d,-d)]:
   D=np.roll(z,(a,b),(0,1))-z
   ao+=np.clip((D-d*.6)/d,0,1)*np.clip(1-D/(5*d),0,1)/32
 v=(L*(1-gaussian_filter(ao,1.6)*.93))[:,:,None]*np.array([192,198,203])
 v[ids==0]=[247,246,243]
 return Image.fromarray(np.clip(v,0,255).astype('u1')),ids
if __name__=='__main__':
 load('Follower')
 for i,a in enumerate([(75,12,20),(30,65,80),(145,-25,50)]):
  im,ids=render(sorted(data),a)
  im.thumbnail((500,500));im.save(f'pr{i}.png')
