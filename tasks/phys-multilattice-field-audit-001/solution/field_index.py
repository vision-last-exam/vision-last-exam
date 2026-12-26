import numpy as np
import json
from scipy.ndimage import maximum_filter,median_filter,gaussian_filter
from scipy.spatial.transform import Rotation
from pathlib import Path
from PIL import Image
def detect(im):
 a=im.astype(float)
 # 3x3 candidate maximum; 12 sigma peak, aperture 20 sigma, robust median annulus.
 cand=(a==maximum_filter(a,size=5))&(a>150)&(a<65535)
 cand[:6]=False;cand[-6:]=False;cand[:,:6]=False;cand[:,-6:]=False
 pts=np.argwhere(cand)
 out=[]
 for yy,xx in pts:
  t=a[yy-5:yy+6,xx-5:xx+6];g=np.mgrid[-5:6,-5:6];rad=np.maximum(abs(g[0]),abs(g[1]))
  if t.min()<0:continue
  bg=np.median(t[rad>=4]); foreground=t[3:8,3:8]
  peak=a[yy,xx]-bg; snr=(foreground.sum()-25*bg)/np.sqrt(max(25*bg,1))
  if peak<12*np.sqrt(max(bg,1)) or snr<30:continue
  w=np.maximum(foreground-bg,0);sx=np.arange(-2,3)
  out.append((xx+.5+np.sum(w*sx[None,:])/w.sum(),yy+.5+np.sum(w*sx[:,None])/w.sum(),float(snr),float(peak/np.sqrt(max(bg,1))),xx,yy))
 return out
def make_index(geom):
 A=np.array(geom['A_at_scan_points']);s0=-np.array(geom['beam_direction'])/geom['wavelength_A'];o=np.array(geom['origin_mm']);f=np.array(geom['fast_axis']);s=np.array(geom['slow_axis']);mat=[];rot=[]
 for frame in range(25):
  z=np.linspace(frame,frame+1,101);t=np.minimum(np.floor(z).astype(int),24);b=z-t
  M=(1-b)[None,:,None,None]*A[:,t]+b[None,:,None,None]*A[:,t+1]
  mat.append(np.linalg.inv(M))
  rot.append(Rotation.from_rotvec(-z[:,None]*geom['oscillation_deg']*np.pi/180*np.array(geom['rotation_axis'])).as_matrix())
 def index(x,y,frame):
  d=o+geom['pixel_size_mm'][0]*x*f+geom['pixel_size_mm'][1]*y*s
  q=d/np.linalg.norm(d)/geom['wavelength_A']-s0
  q=rot[frame]@q
  h=np.einsum('lsij,sj->lsi',mat[frame],q)
  rounded=np.rint(h);dist=np.linalg.norm(h-rounded,axis=-1)
  l,j=np.unravel_index(dist.argmin(),dist.shape);hh=rounded[l,j].astype(int)
  other=dist.copy();other[l,np.all(rounded[l]==hh,axis=1)]=999
  mid=dist[:,50];ml=mid.argmin()
  return [int(l),*map(int,hh)],float(other.min()-dist[l,j]),float(dist[l,j]),[int(ml),*map(int,rounded[ml,50])]
 return index
def run(p):
 geom=json.loads((p/'calibration.json').read_text());index=make_index(geom)
 fields=json.loads((p/'fields.json').read_text());result={}
 for field in fields:
  names=[]
  for f in field['frames']:
   frame=f['scan_frame'];im=np.asarray(Image.open(p/f['file']));ox,oy=field['origin_xy']
   for x,y,snr,peak,xx,yy in detect(im):
    a,gap,error,mid=index(ox+x,oy+y,frame)
    names.append([frame,*a])
  result[field['id']]=sorted(names)
 return result
if __name__=='__main__':
 import sys
 p=Path(sys.argv[1] if len(sys.argv)>1 else '/workspace')
 (p/'answer.json').write_text(json.dumps({'fields':run(p)}))
