from pathlib import Path as P
import json,sys,math
import numpy as np
from PIL import Image
def objects(g):
 v=np.array(Image.open(g)).astype(int)
 for j in np.unique(v)[1:]:
  x=v==j
  a=x.sum()
  if a<400 or a>45000:continue
  ys,xs=np.where(x)
  if min(xs.min(),ys.min(),511-xs.max(),511-ys.max())<=1:continue
  c=cv2.findContours(np.uint8(x),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0]
  if len(c)>1:continue
  yield int(j),int(a),round(xs.mean()),round(ys.mean()),x
import hashlib,shutil
s=P(sys.argv[2])/'field/pebble/APF_2' 
o=P(sys.argv[1])
def rotate(m,x,y,t):
 mat=cv2.getRotationMatrix2D((float(x),float(y)),-t,1);mat[:,2]+=[144-x,144-y]
 return cv2.warpAffine(np.uint8(m),mat,(289,289),flags=cv2.INTER_NEAREST)
o.mkdir(exist_ok=True,parents=True)
if s.is_dir():
 names=['DS8-S2_3','GU_bar7_0','Simme_1633_2','GU_Bar_7_DJI_0308_1','Luetschine_1652_2']
 import cv2
 rec=[];checks={}
 for k,n in zip('ABCDE',names):
  f,=s.glob('*/'+n+'.jpg');g=f.with_name(n+'_mask.tif')
  Image.open(f).convert('RGB').save(o/(k+'.png'))
  checks[k]=[str(f.relative_to(s)),*[hashlib.sha256(w.read_bytes()).hexdigest() for w in (f,g)]]
  for j,a,x,y,m in objects(g):
   if a>=625 and a<18000:
    u=rotate(m,x,y,0)
    if u.sum()!=a or np.max(np.hypot(*[z-144 for z in np.where(u)]))>=142:continue
    rec.append((k,j,a,x,y,m))
 def outline(m,x,y):
  v=cv2.findContours(np.uint8(m),cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0][0].reshape(-1,2).astype(float)-[x,y]
  v=np.vstack([v,v[0]]);s0=np.r_[0,np.linalg.norm(np.diff(v,axis=0),axis=1).cumsum()]
  b=np.column_stack([np.interp(np.arange(256)*s0[-1]/256,s0,t) for t in v.T])
  coeff=np.fft.rfft(b,axis=0);coeff[12:]=0
  return np.fft.irfft(coeff,axis=0)
 def draw(v,angle,flip,scale):
  t=np.deg2rad(angle)
  c,s=np.cos(t),np.sin(t)
  p=(v*[(-1 if flip else 1),1])@np.array([[c,s],[-s,c]])
  z=np.zeros((1024,1024),np.uint8)
  pts=np.int32(np.rint(4*(p*scale+127.5)+1.5))
  assert pts.min()>=0 and pts.max()<1024
  cv2.fillPoly(z,[pts],255)
  return cv2.resize(z,(256,256),interpolation=cv2.INTER_AREA)
 def signature(v):
  w=v[:,0]+1j*v[:,1]
  return w
 O=[outline(m,x,y) for k,j,a,x,y,m in rec]
 W=np.stack([signature(v) for v in O]);W=W/np.mean(abs(W)**2,axis=1,keepdims=True)**.5;F=np.fft.fft(W,axis=1)
 def err(i):
  x=W[i];n=np.mean(abs(x)**2);y=W
  u=np.fft.fft(x)
  def residual(z):
   c=np.abs(np.fft.ifft(z*u.conjugate(),axis=1)/256).max(1)
   return np.sqrt(np.maximum(0,(np.mean(abs(y)**2,axis=1)+n-2*c)/n))
  e=residual(F);e[i]=100
  alt=residual(np.fft.fft(y[:,::-1].conj(),axis=1));return min(float(e.min()),float(alt.min()))
 ranks=sorted([(err(i),i) for i in range(len(O)) if np.max(np.linalg.norm(O[i],axis=1))<123],reverse=True)
 (o/'rank.json').write_text(json.dumps([[*rec[i][:5],float(e)] for e,i in ranks]))
 chosen=ranks[:18]
 rng=np.random.default_rng(19882);rng.shuffle(chosen)
 g=[];audit=[]
 for ii,(e,i) in enumerate(chosen):
  k,j,a,x,y,m=rec[i];t=int(rng.integers(0,360));flip=int(rng.integers(0,2))
  b=draw(O[i],t,flip,110/np.max(np.linalg.norm(O[i],axis=1)))
  Image.fromarray(b).save(o/f'cast_{ii+1:02}.png')
  g.append([k,x,y,flip,t]);audit.append([j,a,t,flip,round(e,5)])
 (o/'gt.json').write_text(json.dumps(g))
 (o/'audit.json').write_text(json.dumps([checks,audit]))
else:
 raise FileNotFoundError(s)
