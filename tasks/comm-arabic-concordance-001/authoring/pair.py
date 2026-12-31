"""Associate opposite photographs using faint mirrored offset ink."""
import numpy as np,cv2 as cv
from pathlib import Path
def scan(src):
 return cv.imread(str(Path(src)/'folio.jpg'),0).reshape(32,160,16,96).transpose(0,2,1,3).reshape(512,160,96)
def recover(a):
 v=a.astype('float32')
 # Flatten local paper brightness. Separate strong ink from pale reverse impressions.
 smooth=lambda x,s:np.array([cv.GaussianBlur(y,(0,0),s) for y in x])
 paper=np.array([cv.morphologyEx(y,cv.MORPH_CLOSE,np.ones((13,13),np.uint8)) for y in v])
 optical=smooth(paper,4)-v
 mark=smooth(np.clip(optical-29,0,130),.7)
 pale=np.minimum(optical,21)-np.minimum(np.maximum(optical-21,0)*.8,21)
 pale=np.where(smooth(mark,1.7)>10,0,np.clip(pale,-8,22))
 def band(p):
  b=(smooth(p,.85)-smooth(p,3.5))[:,4:-4,4:-4].reshape(512,76,2,44,2).mean((2,4))
  return b/np.sqrt((b*b).sum((1,2)))[:,None,None]
 x,y=band(mark),band(pale)
 def similarity(X):
  r=X.reshape(512,-1)@y.reshape(512,-1).T
  return (r+r.T)*.5
 s=np.stack([similarity(x[:,:,::-1]),similarity(x[:,::-1])])
 # Condition the comparison on portions where face-side ink does not obscure
 # the reverse-side trace. Estimate the cross-opacity response in both directions.
 quiet=smooth(mark,1.15)<3
 def compact(z):return z[:,4:-4:2,4:-4:2].reshape(512,-1).astype("float32")
 q=compact(quiet)
 z=compact(smooth(v,.62)-smooth(v*quiet,4)/np.maximum(smooth(quiet.astype("f"),4),1e-5));z=(z-(z*q).sum(1,keepdims=True)/q.sum(1,keepdims=True))*q
 for r,flip in enumerate([mark[:,:,::-1],mark[:,::-1]]):
  u=compact(smooth(flip,1)-smooth(flip,4))
  cov=-(u@z.T)
  var=(u*u)@q.T-(u@q.T)**2/q.sum(1)
  c=cov/np.sqrt(np.maximum(var,1)*((z*z).sum(1)+1e-6))
  s[r]=.83*(c+c.T)*.5+.17*s[r]
 s0=s.copy()
 z=compact(smooth(v,.62)-smooth(paper,6));z=(z-(z*q).sum(1,keepdims=True)/q.sum(1,keepdims=True))*q
 for r,flip in enumerate([mark[:,:,::-1],mark[:,::-1]]):
  u=compact(smooth(flip,1))
  cov=-(u@z.T)
  var=(u*u)@q.T-(u@q.T)**2/q.sum(1)
  c=cov/np.sqrt(np.maximum(var,1)*((z*z).sum(1)+1e-6))
  s[r]=.8*s0[r]+.2*(c+c.T)*.5
 # Include the slower-varying paper tone in shadowed corner fragments.
 cue=np.stack([similarity(x[:,:,::-1]),similarity(x[:,::-1])])
 s=s*.72+cue*.28
 mat=s.max(0)
 np.fill_diagonal(mat,-10)
 di,dj=np.triu_indices(512,1)
 pick=np.argsort(-mat[di,dj])
 chosen=set();links=[]
 for n in pick:
  i,j=int(di[n]),int(dj[n])
  if i in chosen or j in chosen:continue
  links.append((i,j,int(s[:,i,j].argmax()),float(mat[i,j])))
  chosen.update([i,j])
  if len(links)==256:break
 return links
