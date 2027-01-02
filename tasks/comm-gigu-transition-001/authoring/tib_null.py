"""Arguments: path to the task directory. Requires OpenCV, NumPy and Pillow."""
import cv2,numpy as np,math,sys
from pathlib import Path as P
from PIL import Image
def split(s):
 s=np.asarray(s);w=np.cumsum(s,axis=0);n=len(w)
 return 1+int(np.argmax([i*(n-i)*(s[:i].mean()-s[i:].mean())**2 if 5<=i<=n-5 else -1 for i in range(1,n)]))
def likelihood(a):
 def f(i,j):return sum(v*math.log(v/(i+j))for v in (i,j)if v)
 x,y=map(sum,zip(*a))
 l=m=0;out=[]
 for k,(r,t)in enumerate(a,1):
  l+=r;m+=t
  if min(l+m,x+y-l-m)>=50:out.append((f(l,m)+f(x-l,y-m),-k))
 return -max(out)[1] if out else 0
panels=sorted((P(sys.argv[1])/'environment/assets').glob('*.png'))
rows=[];w=[];h=[]
for f in panels:
 a=np.asarray(Image.open(f))
 for b in np.split(a,8 if f.stem=='01'else 9,axis=0):rows.append(b);w.append(b.shape[1]);h.append(b.shape[0])
assert len(rows)==197
print('SSE splits width, height, total ink, per pixel ink',split(w),split(h),split([np.sum(x<128)for x in rows]),split([np.mean(x<128)for x in rows]))
def bounds(b,thr):
 n,q,stats,u=cv2.connectedComponentsWithStats((b<thr).astype('uint8'),8)
 points=[]
 for i,(x,y,W,H,s) in enumerate(stats):
  if not i or not 4<=H<=30 or not 5<=W<=65 or not 1.0<=W/H<=6 or s<12:continue
  z,r=np.nonzero(q[y:y+H,x:x+W]==i)
  points.append([float(u[i,1]/len(b)),W,H,s,np.sign(np.mean((r-r.mean())*(z-z.mean())))])
 return np.array(points).reshape(-1,5)
for thr in [72,128,184]:
 items=[bounds(x,thr)for x in rows]
 a=[]
 for top in [.25,.35,.45]:
  for m in [7,12,18]:
   pairs=[]
   for x in items:
    v=x[(x[:,0]<top)&(x[:,1]>=m),4]
    pairs.append((sum(v>0),sum(v<0)))
   a.append(likelihood(pairs))
 print(thr,a)
