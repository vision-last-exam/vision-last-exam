"""Recover shaft and retainer turn counts without a speed sensor."""
from pathlib import Path
import os,json
import numpy as np
import cv2 as cv
from scipy.ndimage import uniform_filter1d
cv.setNumThreads(1)


from scipy.ndimage import gaussian_filter1d
from scipy.signal import savgol_filter

def phases(a):
    # Polar coordinates about the housing. The samples are counterclockwise.
    n = 720
    r = np.arange(100,282,2)
    t = -np.arange(n)*2*np.pi/n
    x = ((406.5+r[:,None]*np.cos(t))*a.shape[2]/800-.5).astype('f')
    y = ((416.5+r[:,None]*np.sin(t))*a.shape[1]/800-.5).astype('f')
    w = np.stack([cv.remap(im,x,y,cv.INTER_LINEAR) for im in a]).astype('f')
    q = (np.maximum(0,220-w[:,20:29])**1.25).mean(1)
    # Only the short dark notch persists over this annulus.
    s = uniform_filter1d(q,36,axis=1,mode='wrap').argmax(1)
    k = np.arange(-28,29)
    p = q[np.arange(len(q))[:,None],(s[:,None]+k)%n]
    c = (s + p@k/p.sum(1))/n
    # The sixteen-fold harmonic is less affected by specular highlights.
    g = np.fft.ifft(w[:,54:86].mean(1),axis=1)
    h = np.angle(g[:,16])/(2*np.pi*16)
    first = np.angle(g[:,8])/(2*np.pi*8)
    return c,h,first

def template(v,step=.001,l=24):
 t=np.arange(0,1,step)
 b=np.ones(len(v))
 def mat(x):
  e=2*np.pi*x[:,None]*np.arange(1,l+1)
  return np.c_[np.ones(len(x)),np.sin(e),np.cos(e)]
 return t,mat(t)@np.linalg.pinv(mat(v))

def corr(A,B):
 def zp(x):return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),.001)
 return zp(A)@zp(B).T

def circle(z):return (z+.5)%1-.5

def calib(full):
 theta,h,coarse=phases(full)
 # Restore the cage phase modulo 1/8 from the first and second harmonics
 z=h+(np.round((coarse-h)*16)+1)/16
 return theta,z*8

def fitprofile(A,B,v,order=12,rate=.0025,cent=True,normalize=True):
 def pre(x):
  x=x.astype('f').reshape(len(x),-1)
  return x-x.mean(1,keepdims=True)if cent else x
 a=pre(A);b=pre(B)
 avg=a.mean(0);a-=avg;b-=avg
 h,X=template(v,rate,order)
 S=X@a
 if normalize:return h,corr(b,S)
 return h,-((b**2).sum(1)[:,None]+(S**2).sum(1)[None,:]-2*b@S)/np.sum(a.var(0))

def unwind(stamp,dt,limit=38):
 d=np.unwrap(2*np.pi*np.diff(stamp))/2/np.pi
 shift=np.ceil(-min(d))
 speed=(d+shift)/dt
 assert min(speed)>=0 and max(speed)<limit and max(speed)+1/dt>limit, (min(speed),max(speed),limit)
 return np.r_[0,np.cumsum(d+shift)]

def derate(x,y,low=.375,high=.38):
 grid=np.arange(low,high+1e-8,1e-5)
 r=np.exp(2j*np.pi*(y[:,None]-x[:,None]*8*grid[None])).mean(0)
 p=abs(r).argmax()
 return grid[p],np.angle(r[p])/2/np.pi

def invert(F,train,test,order=12,border=0,reg=.055,sd=2,span=9,nn=False):
 a,z=calib(F)
 m=np.r_[126+border:208-border,605+border:692-border]
 n=np.arange(375+border,444-border)
 def match(cols,t,p):
  if nn:
   u=train[:,cols].astype(float);v=test[:,cols].astype(float)
   u-=u.mean(1,keepdims=True);v-=v.mean(1,keepdims=True)
   mu=u.mean(0)
   return t,corr(v-mu,u-mu)
  return fitprofile(train[:,cols],test[:,cols],t,p)
 l,s=match(n,a,order);k,u=match(m,z,8)
 x=unwind(l[s.argmax(1)],.04)
 sm=savgol_filter(x,span,2)if span else x
 scale,phase=derate(sm,k[u.argmax(1)])
 init=8*scale*sm+phase
 D=circle(k[None,:]-init[:,None])
 cost=u-reg*(D/.15)**2
 d=D[np.arange(len(test)),np.argmax(cost,axis=1)]
 y=scale*sm+(gaussian_filter1d(d,sd)if sd else d)/8
 return np.stack([sm-sm[0],y-y[0]])

def solve(root):
    F = np.stack([cv.imread(str(p),0) for p in sorted((root/'calibration').glob('*.png'))])
    C = cv.imread(str(root/'reference.png'),0)
    Q = cv.imread(str(root/'scan.png'),0)
    y = invert(F,C,Q)
    return {f'F{i:03d}':y[:,i].round(6).tolist() for i in range(1,len(Q))}

if __name__=='__main__':
    d = Path(os.environ.get('VLE_WORKSPACE_DIR','/workspace'))
    (d/'answer.json').write_text(json.dumps(solve(d),indent=2),encoding='utf-8')
