"""Stability and baselines from exported pixels only. No archive, network or labels needed."""
from pathlib import Path
import sys, json
import numpy as np
from PIL import Image
import cv2
cv2.setNumThreads(1)
root = Path(sys.argv[1])
def panels(f):
    return np.asarray(Image.open(root/f),dtype=np.float32).reshape(-1,128,128)
r,n,s,m = panels('reflectance.png')
a,b = np.stack([panels('radar_%03d.png'%i)-128 for i in range(1,161)]).transpose(1,0,2,3)
def blur(v,width):
    return cv2.GaussianBlur(v,(0,0),width) if width else v
def norm(v):
    x = v.reshape(-1,r.size)
    x = x - x.mean(1,keepdims=True)
    return x/(np.linalg.norm(x,axis=1,keepdims=True)+1e-10)
def top(x,bank):
    cor=(bank @ norm(x).T).ravel()
    return [[int(i+1),round(float(cor[i]),5)] for i in np.argsort(-cor)[:3]]
def matrix(z,width):
    return norm(np.stack([blur(t,width) for t in z]))
def optical(pre=60,post=80,low=33):
    ok=(r<pre)&(s<post)&(n>low)&(m>low)
    return ok*((n-r)/(n+r+1e-6)-(m-s)/(m+s+1e-6))
results={}
x=optical()
for tag,y in [('A',a),('B',b),('amplitude',abs(a)),('contrast',b-a),('power',b+a),('magnitude',abs(a)+abs(b))]:
    bank=matrix(y,2)
    results[tag]=top(blur(x,2),bank)
    results[tag+'-inverse']=top(blur(-x,2),bank)
    results[tag+'-raw-red']=top(s-r,norm(y))
    results[tag+'-raw-NIR']=top(m-n,norm(y))
sweep=[]
for w in (1,1.5,2,2.5,3,4):
    bank=matrix(abs(a),w)
    for u in (50,60,70):
        for v in (70,80,90):
            for low in (24,33,42):
                sweep.append([w,u,v,low,top(blur(optical(u,v,low),w),bank)])
bank=matrix(abs(a),2)
for name,sig in [('red',s-r),('infrared',m-n),('unscreened',optical(256,256,-1)),('raw-before',n-r),('raw-after',m-s)]:
    results[name]=top(blur(sig,2),bank)
satellite=blur(x,2)
areas={}
for i in range(4):
    for j in range(4):
        q=satellite.copy()
        q[32*i:32*(i+1),32*j:32*(j+1)]=0
        areas[str(i*4+j)]=top(q,bank)
print(json.dumps(dict(scores=results,sweep=sweep,omitted=areas)))
