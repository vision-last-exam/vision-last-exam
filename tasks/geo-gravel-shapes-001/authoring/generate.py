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
s=P(sys.argv[2])/'field/pebble/APF_2' if len(sys.argv)>2 else P(__file__).resolve().parent/'source'
o=P(sys.argv[1])
def rotate(m,x,y,t):
 mat=cv2.getRotationMatrix2D((float(x),float(y)),-t,1);mat[:,2]+=[144-x,144-y]
 return cv2.warpAffine(np.uint8(m),mat,(289,289),flags=cv2.INTER_NEAREST)
if (s/'train').is_dir():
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
 ranks=sorted([(err(i),i) for i in range(len(O)) if rec[i][1] not in (9,645) and np.max(np.linalg.norm(O[i],axis=1))<123],reverse=True)
 print([(round(x,3),rec[i][:5]) for x,i in ranks[:24]],flush=True)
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
 for f in [*s.glob('*.png'),*s.glob('*.json')]:shutil.copyfile(f,o/f.name)
(o/'meta.json').write_text(json.dumps(dict(title='Identify scale-normalized impressions of partly occluded gravel',slug='geo-gravel-shapes-001',source_platform='Zenodo ImageGrains 2.0',source_id='17866827 APF2 DS8 GU Simme Luetschine',source_license='CC-BY-4.0',capability='III. Super-Decoding',rule='Locate 15 of 18 centers within 11 pixels and recover handedness and angle to 22 degrees for at least 12 of those.')))
(o/'instruction.md').write_text("""Recover the source of each of 18 smooth impressions cast_01.png through cast_18.png from the five real gravel photographs A.png through E.png. Each white shape traces the visible part of a different grain. It may have been partly occluded by another stone, a leaf or a survey card. All selected outlines lie within the photo borders. Shadows are not included in the intended outlines.

The outline is centered on the rounded centroid of the original annotated visible area and smoothed to remove small irregularities. It is optionally reflected left-right around its own center, then rotated clockwise, then drawn with anti-aliasing. Each outline has been independently scaled so the farthest outline point is about 110 pixels from the cast center. Scaling is uniform along both axes. Only shape is preserved, not absolute size. The photo area of each selected grain is at least 625 and under 18000 square pixels. The original masks and their smoothed outlines can differ slightly.

Write /workspace/answer.json as an array in order 01 through 18. Each item is [photo,x,y,mirror,angle]. Use the uppercase letter A, B, C, D or E for photo. Give the centroid in the original photograph in pixel coordinates 0 through 511, origin upper left, x right, y down. Give integer 1 if reflected and integer 0 otherwise. Give the clockwise angle after this optional reflection in degrees from 0 inclusive to 360 exclusive. A tip pointing upward after reflection and rightward in the impression means 90 degrees. Decimal numbers are allowed for coordinates and angle.

At least 15 locations must have the correct photograph and lie within Euclidean distance 11 of the reference centroid. For at least 12 of those correct locations you must also get the mirror flag right and the angle within 22 degrees by circular distance.""")
(o/'judge.py').write_text("""import math
def score(a,g):
 hit=pose=0
 for p,q in zip(a,g):
  if p[0]==q[0] and math.dist(p[1:3],q[1:3])<=11+1e-10:
   hit+=1
   pose+=int(p[3]==q[3] and abs((p[4]-q[4]+180)%360-180)<=22+1e-10)
 return hit,pose
def judge(answer,gt):
 if type(answer)!=list or len(answer)!=len(gt):return False
 for p in answer:
  if type(p)!=list or len(p)!=5 or type(p[0])!=str or p[0] not in list('ABCDE'):return False
  if not all(type(p[i]) in (int,float) for i in (1,2,4)):return False
  if not(0<=p[1]<=511 and 0<=p[2]<=511 and type(p[3])==int and p[3] in [0,1] and 0<=p[4]<360):return False
 hit,pose=score(answer,gt)
 return hit>=15 and pose>=12
""")
(o/'notes.md').write_text("""Use the range of possible areas to filter candidates. Normalize the outline scale to compare the spacing of corners and concavities. Compare shape, shadows and occlusions, testing both signs of curvature in order. To return the impression to its source, undo the clockwise rotation before undoing reflection. The source IDs, areas, clockwise angles, reflection flags and contour dissimilarities follow the file hashes. Contours are resampled at 256 equal arc-length intervals, smoothed by retaining harmonics up to order 11 and rasterized at fourfold resolution. The nearest alternate among centered candidates includes reflected versions of the same stone. The dissimilarity measures the relative RMS discrepancy after RMS normalization and aligning cyclic offsets and rotations. Reference locations come directly from the original labeled area, preserving the center even for asymmetric occlusions.\n\n"""+(o/'audit.json').read_text())
