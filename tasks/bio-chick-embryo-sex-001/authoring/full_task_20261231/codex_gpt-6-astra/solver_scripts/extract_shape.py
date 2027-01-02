from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import cv2,time
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks
cv2.setNumThreads(1)
Y,X=np.mgrid[:256,:256]

def extract(path):
 cv2.setNumThreads(1)
 im=cv2.imread(path,0).astype(np.float32)
 sm=cv2.GaussianBlur(im,(0,0),1)
 mask=cv2.erode((cv2.GaussianBlur(im,(0,0),2)>max(1,im.max()*.035)).astype('uint8'),np.ones((11,11),'uint8')).astype(bool)
 if mask.sum()<100:mask=(X-128)**2+(Y-128)**2<100**2
 center=cv2.GaussianBlur(im,(0,0),6)[80:176,80:176]
 cy,cx=np.unravel_index(np.argmax(center),center.shape);cy+=80;cx+=80
 rr=np.hypot(X-cx,Y-cy)
 regs=[mask,mask&(rr<32),mask&(rr>=32)&(rr<64),mask&(rr>=64)&(rr<96),mask&(rr>=96)]
 out=[];names=[]
 def add(name,v):
  z=np.asarray(v).ravel();out.extend(z);names.extend([name] if len(z)==1 else [f'{name}_{i}' for i in range(len(z))])
 def describe(z):
  if len(z)==0:return np.zeros(9)
  return [np.mean(z),np.std(z),*np.percentile(z,[0,10,25,50,75,90,100])]
 def regional(name,z):
  for j,r in enumerate(regs):add(name+f'_r{j}',describe(z[r]))
 add('heart_offset',[cx-128,cy-128,np.hypot(cx-128,cy-128)])
 # High-pass contrast in units of the bright vascular tail.
 for base_scale in [6,12,24]:
  base=cv2.GaussianBlur(im,(0,0),base_scale)
  res=sm-base
  scale=max(np.percentile(res[mask],99),1)
  add(f'contrast{base_scale}',scale)
  res/=scale
  regional(f'norm{base_scale}',res)
  for th in [.12,.25,.4,.6]:
   binary=(res>th)&mask
   n,lbl,stats,_=cv2.connectedComponentsWithStats(binary.astype('uint8'),8)
   areas=stats[1:,4]
   keep=np.r_[False,areas>=8]
   binary=keep[lbl]
   skel=cv2.ximgproc.thinning(binary.astype('uint8')*255)>0
   neighbors=cv2.filter2D(skel.astype('uint8'),-1,np.ones((3,3),'uint8'))-skel
   ends=skel&(neighbors==1);branch=skel&(neighbors>=3)
   dist=cv2.distanceTransform(binary.astype('uint8'),cv2.DIST_L2,5)
   tag=f'b{base_scale}_t{th}'
   for j,r in enumerate(regs):
    area=max(r.sum(),1);vein=binary&r;sk=skel&r
    add(tag+f'_r{j}',[vein.sum()/area,sk.sum()/area,(ends&r).sum()/area,(branch&r).sum()/area])
    add(tag+f'_width{j}',describe(dist[sk]))
   add(tag+'_areas',describe(areas[areas>=8]))
   add(tag+'_counts',[np.sum(areas>=a) for a in [1,4,8,16,32,64,128,256,512]])
   # Distribution of connected skeleton segments between branch points.
   segments=skel&~cv2.dilate(branch.astype('uint8'),np.ones((3,3),'uint8')).astype(bool)
   ns,sl,ss,sc=cv2.connectedComponentsWithStats(segments.astype('uint8'),8)
   a=ss[1:,4];good=np.flatnonzero(a>=5)+1
   lengths=[];torts=[];orientations=[]
   for label in good:
    x,y,w,h,_=ss[label]
    yy,xx=np.where(sl[y:y+h,x:x+w]==label)
    pts=np.column_stack([xx,yy]).astype(float)
    eig=np.linalg.eigvalsh(np.cov(pts.T))
    elong=np.sqrt(max(eig[-1],0)/(max(eig[0],0)+.2))
    endpoints=np.column_stack(np.where(ends[y:y+h,x:x+w]&(sl[y:y+h,x:x+w]==label)))
    if len(endpoints)>=2:chord=np.sqrt(np.max(np.sum((endpoints[:,None]-endpoints[None,:])**2,axis=2)))
    else:chord=np.hypot(w-1,h-1)
    lengths.append(len(xx));torts.append(len(xx)/(chord+1));orientations.append(elong)
   add(tag+'_segments',describe(np.array(lengths)))
   add(tag+'_tortuosity',describe(np.array(torts)))
   add(tag+'_elongation',describe(np.array(orientations)))
 # Polar vascular profile: angular frequency/branch count and continuity with radius.
 theta=np.linspace(0,2*np.pi,360,endpoint=False)
 radii=np.arange(12,121,4)
 mx=(cx+np.cos(theta)[None,:]*radii[:,None]).astype(np.float32)
 my=(cy+np.sin(theta)[None,:]*radii[:,None]).astype(np.float32)
 pol=cv2.remap(sm,mx,my,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
 pvalid=cv2.remap(mask.astype('uint8'),mx,my,cv2.INTER_NEAREST)>0
 for i,row in enumerate(pol):
  if not pvalid[i].all():row[~pvalid[i]]=np.mean(row[pvalid[i]]) if pvalid[i].any() else 0
 for region,(lo,hi) in enumerate([(12,40),(40,68),(68,96),(96,124),(12,124)]):
  subset=(radii>=lo)&(radii<hi);p=pol[subset];valid=pvalid[subset]
  dif=p-gaussian_filter1d(p,12,axis=1,mode='wrap')
  sd=np.maximum(dif.std(axis=1,keepdims=True),1)
  norm=dif/sd
  pow=np.abs(np.fft.rfft(p-p.mean(1,keepdims=True),axis=1))**2
  denom=np.maximum(pow[:,1:].sum(1),1)
  for aa,bb in [(1,3),(3,6),(6,10),(10,16),(16,25),(25,40),(40,70),(70,181)]:
   add(f'polar{region}_freq{aa}',describe(pow[:,aa:bb].sum(1)/denom))
  peaks=[];widths=[];prom=[]
  for row in norm:
   inds,props=find_peaks(np.r_[row,row,row],prominence=.4,width=1,distance=4)
   use=(inds>=360)&(inds<720)
   peaks.append(use.sum());widths.extend(props['widths'][use]);prom.extend(props['prominences'][use])
  add(f'polar{region}_peaks',describe(np.array(peaks)))
  add(f'polar{region}_width',describe(np.array(widths)))
  add(f'polar{region}_prom',describe(np.array(prom)))
  add(f'polar{region}_contrast',describe(sd.ravel()))
  for step in [1,2,4]:
   if len(norm)>step:
    corr=[];shifts=[]
    for a,b in zip(norm[:-step],norm[step:]):
     c=np.array([np.mean(a*np.roll(b,j)) for j in range(-8,9)])
     corr.append(c.max());shifts.append(abs(np.argmax(c)-8))
    add(f'polar{region}_corr{step}',describe(np.array(corr)))
    add(f'polar{region}_shift{step}',describe(np.array(shifts)))
   else:
    add(f'polar{region}_corr{step}',np.zeros(9));add(f'polar{region}_shift{step}',np.zeros(9))
 return np.nan_to_num(np.array(out,dtype=np.float32)),names

if __name__=='__main__':
 paths=sorted(str(p) for p in Path('reference/images').glob('*.jpg'))+sorted(str(p) for p in Path('query').glob('*/*/*.jpg'))
 t=time.time();feats=[]
 with ProcessPoolExecutor(max_workers=8) as pool:
  for i,(f,names) in enumerate(pool.map(extract,paths,chunksize=4)):
   feats.append(f)
   if (i+1)%250==0:print(i+1,'/',len(paths),'time',round(time.time()-t,1),flush=True)
 np.savez_compressed('shape_features.npz',X=np.array(feats),paths=np.array(paths),names=np.array(names))
 print('SAVED',np.array(feats).shape,'seconds',time.time()-t,flush=True)
