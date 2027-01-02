from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import cv2,numpy as np,time
cv2.setNumThreads(1)
Y,X=np.mgrid[:256,:256];R=np.hypot(X-128,Y-128)
def extract(path):
 cv2.setNumThreads(1);im=cv2.imread(path,0).astype(np.float32)
 sm=cv2.GaussianBlur(im,(0,0),2)
 mask=cv2.erode((sm>max(1,im.max()*.035)).astype('uint8'),np.ones((15,15),'uint8')).astype(bool)
 if mask.sum()<100:mask=R<100
 hp=im-cv2.GaussianBlur(im,(0,0),10);q90=np.percentile(hp[mask],90)
 regs=[mask,mask&(R<32),mask&(R>=32)&(R<64),mask&(R>=64)&(R<96),mask&(R>=96),mask&(hp>q90),mask&(hp<=0),mask&(hp>0)&(hp<=q90)]
 out=[];names=[]
 def add(n,v):
  v=np.asarray(v).ravel();out.extend(v);names.extend([n] if len(v)==1 else [f'{n}_{k}' for k in range(len(v))])
 def stat(n,z):
  for j,r in enumerate(regs):
   v=z[r]
   if len(v)<10:v=np.zeros(10)
   add(n+f'_r{j}',[v.mean(),v.std(),*np.percentile(v,[5,25,50,75,90,95,99])])
 for width in [3,5,9,17,33,65]:
  mu=cv2.boxFilter(im,-1,(width,width));var=cv2.boxFilter(im*im,-1,(width,width))-mu*mu
  sd=np.sqrt(np.maximum(var,0));contrast=sd/(mu+1)
  stat(f'cv{width}',contrast)
  stat(f'varmean{width}',var/(mu+1))
 for scale in [.5,1,2,4,8]:
  high=im-cv2.GaussianBlur(im,(0,0),scale)
  stat(f'highrel{scale}',high/(sm+1))
  stat(f'highabsrel{scale}',np.abs(high)/(sm+1))
  for rj,r in enumerate(regs):
   a=high[r];b=im[r]
   add(f'cov{scale}_{rj}',np.corrcoef(a,b)[0,1] if len(a)>10 and a.std()>0 and b.std()>0 else 0)
 # Gray-level co-occurrence matrices with robust, image-relative quantization.
 vals=im[mask];mean=vals.mean();sd=max(vals.std(),1)
 quant=np.clip(((im-mean)/sd+2)*3.2,0,15).astype('uint8')
 for lag in [1,2,4,8,16]:
  for rj,r in enumerate([mask,mask&(R<64),mask&(R>=64)]):
   matrix=np.zeros((16,16))
   for dy,dx in [(0,lag),(lag,0),(lag,lag),(lag,-lag)]:
    ya=slice(max(dy,0),min(256,256+dy));yb=slice(max(-dy,0),min(256,256-dy))
    xa=slice(max(dx,0),min(256,256+dx));xb=slice(max(-dx,0),min(256,256-dx))
    good=r[ya,xa]&r[yb,xb]
    code=quant[ya,xa][good].astype(int)*16+quant[yb,xb][good]
    matrix+=np.bincount(code,minlength=256).reshape(16,16)
   matrix=(matrix+matrix.T);matrix/=max(matrix.sum(),1)
   i,j=np.mgrid[:16,:16];d=np.abs(i-j)
   pi=matrix.sum(0);pj=matrix.sum(1);mi=(pi*np.arange(16)).sum();mj=(pj*np.arange(16)).sum()
   vi=(pi*(np.arange(16)-mi)**2).sum();vj=(pj*(np.arange(16)-mj)**2).sum()
   add(f'glcm{lag}_{rj}',[(matrix*d*d).sum(),(matrix*d).sum(),(matrix/(1+d*d)).sum(),(matrix**2).sum(),-(matrix*np.log(matrix+1e-12)).sum(),(matrix*(i-mi)*(j-mj)).sum()/np.sqrt(vi*vj+1e-6)])
   add(f'glcmdiff{lag}_{rj}',[matrix[d==k].sum() for k in range(16)])
 return np.nan_to_num(np.array(out,dtype=np.float32)),names
if __name__=='__main__':
 paths=sorted(str(p) for p in Path('reference/images').glob('*.jpg'))+sorted(str(p) for p in Path('query').glob('*/*/*.jpg'))
 t=time.time();feats=[]
 with ProcessPoolExecutor(max_workers=8) as pool:
  for i,(f,names) in enumerate(pool.map(extract,paths,chunksize=8)):
   feats.append(f)
   if (i+1)%500==0:print(i+1,'/',len(paths),'time',round(time.time()-t,1),flush=True)
 np.savez_compressed('texture_features.npz',X=np.array(feats),paths=paths,names=names)
 print('SAVED',np.array(feats).shape,'seconds',time.time()-t,flush=True)
