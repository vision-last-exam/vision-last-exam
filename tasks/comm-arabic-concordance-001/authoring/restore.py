"""No generator or reference required. Run on the public contact sheet."""
import sys,json,numpy as np,cv2 as cv
from pathlib import Path
N=16;K=N*N
from pair import scan,recover
def pieces(raw,links):
 used=set();allpieces=[]
 for i,j,rot,w in links:
  if i not in used and j not in used:
   allpieces.append((i,j,rot))
   used.update((i,j))
   if len(allpieces)==256:break
 for i in range(512):
  if i not in used:allpieces.append((i,-1,0))
 allpieces.sort()
 b=np.zeros((256,2,160,96),dtype='float32')
 numbers=[]
 for k,(i,j,r) in enumerate(allpieces):
  b[k,0]=raw[i]
  if j!=-1:
   b[k,1]=raw[j][::-1,:]if r else raw[j][:,::-1]
   rev=b[k,::-1].copy()
   for side in (0,1):
    b[k,side]+=cv.GaussianBlur(np.clip(204-rev[side],0,150),(5,5),1.1)*.15
  numbers.append([i+1,j+1])
 return np.concatenate([b,b[:,:,::-1,::-1],b[:,::-1,:,::-1],b[:,::-1,::-1,:]],0),np.array(numbers)
def scores(X):
 # Compare complex strokes and density on each side independently.
 A=X[:,0].astype('f')
 valid=(A.mean((1,2))>30)
 def normalize(a):
  a=a-a.mean(1)[:,None]
  return a/(np.linalg.norm(a,axis=1)[:,None]+1e-4)
 def sim(a,b):
  a=normalize(a[:,3:-3]);k=a.shape[1]
  return np.max([a@normalize(b[:,i:i+k]).T-.035*abs(i-3) for i in range(7)],axis=0)
 s=sim(A[:,:,-1],A[:,:,0])*.72+sim(A[:,:,-3:].mean(2),A[:,:,:3].mean(2))*.28
 mask=valid[:,None]&valid[None,:]&(np.arange(K*4)[:,None]%K!=np.arange(K*4)%K)
 # Compare the ink profile and tone without allowing arbitrary contrast reversal.
 I,J=np.where((s>.25)&mask)
 err=np.zeros(len(I))
 for i in range(0,len(I),5000):
  l=slice(i,i+5000)
  a=A[I[l],3:-3,-1]
  b=A[J[l],:,0]
  e=abs(a-204).mean(1)
  def quality(j):
   v=b[:,j:j+a.shape[1]]
   mse=np.abs(a-v).mean(1)
   dark=abs(v-204).mean(1)
   return 1-mse/(e+dark+2)-.04*abs(j-3)
  err[l]=np.max([quality(j) for j in range(7)],axis=0)
 s[I,J]=.45*s[I,J]+.65*err-.04
 s[~mask]=-3
 # The opposite face is reversed about the relevant axis.
 b=np.arange(K*4)^(K*(2 if X.shape[2]==160 else 3))
 t=s.T[b][:,b]
 return s,t
def tables(src):
 x=src
 return [scores(x),scores(x.transpose(0,1,3,2))]
def reflect(p,r,c):return (-r if p&1 else r,-c if p in [1,2] else c)
def solve(T,thr=.0):
 opts=[];mats=[];merges=[]
 for axis,(s,t) in enumerate(T):
  h=np.maximum(s,t);l=np.minimum(s,t)
  both=l>=-1.5
  w=np.where(both,(h+l)*.5+.075,h)
  # The best competing seam from either endpoint
  v=np.minimum(w-np.partition(w,-2,axis=0)[-2,:],w-np.partition(w,-2,axis=1)[:,-2,None])
  # A boundary unsupported on both faces is neutral.
  def signal(a):
   # Limit the contribution of blank interline boundaries. The horizontal
   # continuation of multiple strokes has a different null distribution.
   return np.where(a< -1,0,(a-(.54 if axis==0 else .48)).clip(-(.12 if axis==0 else .055),.46))
  merges.append(np.where(h< -1,0,(w-.55)).clip(-.16,.46))
  mats.append((signal(s)+signal(t))*(1-.34*both))
  for i,j in zip(*np.where((v>thr)&(w>.44))):
   opts.append((float(v[i,j]+.42*w[i,j]-.06*axis),int(i),int(j),axis))
 groups=[{k:(0,0,0)}for k in range(K)]
 for score,ii,jj,ax in sorted(opts,reverse=True):
  i,j=ii%K,jj%K;L,R=groups[i],groups[j]
  if L is R:continue
  r,c,p=L[i];rr,cc,q=R[j]
  z=p^(ii//K); dy,dx=reflect(z,ax,1-ax)
  f=z^(jj//K)^q
  new=L.copy()
  for u,(y,x,o) in R.items():
   yy,xx=reflect(f,y-rr,x-cc)
   new[u]=(r+dy+yy,c+dx+xx,f^o)
  if len(set((y,x)for y,x,o in new.values()))!=len(new):continue
  if any(max(a)-min(a)>=N for a in list(zip(*new.values()))[:2]):continue
  if 0 in new:
   y,x,z=new[0]
   if any(min(reflect(z,row-y,col-x))<0 for row,col,_ in new.values()):continue
  if len(new)>6:
   support=[]
   for u in R:
    r1,c1,p1=new[u]
    for k in L:
     r2,c2,p2=new[k]
     if abs(r1-r2)+abs(c1-c2)==1:
      a,b=u+p1*K,k+p2*K
      m=merges[int(r1!=r2)]
      support.append(m[a,b] if r1+c1<r2+c2 else m[b,a])
   if len(support)>=2 and sum(support)<.15:continue
  for u in new:groups[u]=new
 G=max(groups,key=len)
 pose=G.get(0,(0,0,0))[2]
 G={k:(*reflect(pose,r,c),p^pose)for k,(r,c,p) in G.items()}
 r,c=map(min,list(zip(*G.values()))[:2])
 a=np.full((N,N),-1,int)
 for k,(y,x,p) in G.items():a[y-r,x-c]=k+p*K
 return a,(mats,merges)
def refine(a,pair,seed=100):
 fitted,mats=pair
 # Enumerate candidates via the best seam to each current neighbor.
 n,m=mats
 def value(a):
  return sum(t[x,y] for x,y,t in sides(a))
 def sides(a):
  for axis,dy,dx in [(0,0,1),(1,1,0)]:
   for i in range(N-dy):
    for j in range(N-dx):
     x,y=a[i,j],a[i+dy,j+dx]
     if min(x,y)>=0:yield x,y,mats[axis]
 def neighbors(a,r,c):
  for y,x,m in [(r,c+1,n),(r,c-1,n.T),(r+1,c,mats[1]),(r-1,c,mats[1].T)]:
   if 0<=y<N and 0<=x<N and a[y,x]>=0:yield m[:,a[y,x]]
 def match(a,r,c):
  return sum(neighbors(a,r,c),np.zeros(K*4))
 # Normalize the global orientation using the registered corner.
 def orient(a):
  for q in [0,1,2,3]:
   b=a[::-1] if q&1 else a
   if q in [1,2]:b=b[:,::-1]
   b=np.where(b<0,-1,b^(q*K))
   ys,xs=np.where(b>=0)
   for dy in range(-ys.min(),N-ys.max()):
    for dx in range(-xs.min(),N-xs.max()):
     B=np.roll(b,(dy,dx),(0,1))
     if (not np.any((B>=0)&(B%K==0)) and B[0,0]<0) or B[0,0]==0:yield B
 def improve(a):
  a=a.copy()
  if a[0,0]!=0:a[0,0]=0
  while (a<0).any():
   open_ids=np.setdiff1d(np.arange(K),a[a>=0]%K)
   ids=np.concatenate([open_ids+k*K for k in range(4)])
   choices=[]
   for y,x in zip(*np.where(a<0)):
    gain=match(a,y,x)[ids]
    i=gain.argmax()
    choices.append((gain[i]-.7*np.partition(gain,-2)[-2],y,x,ids[i]))
   _,y,x,u=max(choices);a[y,x]=u
  for step in range(12):
   scores=np.array([match(a,*divmod(i,N)) for i in range(K)])
   cur=np.array([scores[i,k] for i,k in enumerate(a.flat)])
   z=scores.reshape(K,4,K).max(1)[:,a.ravel()%K]
   gain=z+z.T-cur[:,None]-cur[None,:]
   gain[0]=gain[:,0]=-10
   changed=False
   used=set()
   for u in np.argsort(gain.ravel())[::-1][:180]:
    i,j=divmod(u,K)
    if gain[i,j]<1e-6:break
    if i in used or j in used:continue
    y,x=divmod(i,N);r,c=divmod(j,N)
    before=a[y,x],a[r,c]
    possible=[]
    a[y,x]=a[r,c]=-1
    left=match(a,y,x);right=match(a,r,c)
    for ka in range(before[1]%K,4*K,K):
     a[y,x]=ka
     if i==j:possible.append((left[ka],ka,ka));continue
     for kb in range(before[0]%K,4*K,K):
      possible.append((left[ka]+match(a,r,c)[kb],ka,kb))
    _,a[y,x],a[r,c]=max(possible)
    if (a[y,x],a[r,c])!=before:changed=True
    used.update((i,j))
   if not changed:break
  return a
 valid=list(orient(a))
 if not valid:return a
 candidates=sorted(map(improve,valid),key=value,reverse=True)
 import ctypes as ct
 fun=ct.CDLL(str(Path("cpu/blocks.so").resolve())).relax
 fun.restype=ct.c_double
 mats=fitted
 inputs=[np.ascontiguousarray(t,dtype=np.float32) for t in mats]
 choices=[]
 for i,g in enumerate(candidates[:8]):
  fit=np.ascontiguousarray(g,dtype=np.int32)
  result=fun(*[ct.c_void_p(x.ctypes.data)for x in [fit]+inputs],seed+i,900000)

  choices.append(fit)
 return max(choices,key=value)
def restore(a,links):
 tiles,numbers=pieces(a,links)
 grid,pair=solve(tables(tiles),0)
 pred=refine(grid,pair)
 ids=numbers[pred%K]
 ids[(pred//K)>=2]=ids[(pred//K)>=2][:,::-1]
 h,v=pair[0]
 score=h[pred[:,:-1],pred[:,1:]].sum()+v[pred[:-1],pred[1:]].sum()
 return [float(score),ids.tolist()]
if __name__=='__main__':
 raw=scan(sys.argv[1])
 edges=recover(raw)
 assert len(edges)==256
 print(json.dumps(restore(raw,edges)[1]))
