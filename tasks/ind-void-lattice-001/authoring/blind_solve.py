import numpy as np, itertools, json
from PIL import Image
x,y,z=np.indices((24,)*3).reshape(3,-1)
def counts(f):
 a=np.asarray(Image.open('images/'+f+'.png'))
 start,n=(200,24) if len(f)==2 else (16,47)
 b=a[start:start+n*16:16,start:start+n*16:16].T.astype(float)
 k=np.rint(-np.log(b/240)/0.06).astype(int)
 assert np.max(abs(b-240*np.exp(-.06*k)))<=1.3
 return k
xy,xz,yz=map(counts,['xy','xz','yz'])
ids=[24*x+y,24*x+z,24*y+z]
targets=[xy,xz,yz]
for f in 'abcd':
 k=counts(f)
 for s,t in itertools.product([-1,1],repeat=2):
  u=x+s*z+23*(s<0)
  v=y+t*z+23*(t<0)
  if np.array_equal(k.sum(1),np.bincount(u.reshape(24,24,24)[:,0,:].ravel(),weights=xz.ravel())) and np.array_equal(k.sum(0),np.bincount(v[:576],weights=yz.ravel())):
   print(f,s,t)
   ids.append(47*u+v)
   targets.append(k)
A=np.stack([a+offset for a,offset in zip(ids,np.cumsum([0]+[k.size for k in targets]))])
B=np.concatenate([k.ravel() for k in targets])
X=np.full(x.size,-1)
def totals(mask):
 return np.bincount(A[:,mask].ravel(),minlength=B.size)
def peel():
 while True:
  R=B-totals(X==1)
  M=totals(X<0)
  assert np.all((R>=0)&(R<=M))
  ones=(X<0)&(R==M)[A].any(0)
  zeros=(X<0)&(R==0)[A].any(0)
  assert not (ones&zeros).any()
  if not (ones|zeros).any(): break
  X[ones]=1
  X[zeros]=0
 print('unknown',sum(X<0),'missing',sum(X==0))
peel()
assert len(ids)==7 and (X>=0).all() and np.array_equal(totals(X==1),B)
missing=np.stack([x,y,z],1)[X==0].tolist()
with open('answer.json','w') as out:
 json.dump({'missing':missing},out)
with open('answer.json') as inp:
 result=json.load(inp)
assert list(result)==['missing']
assert len(set(map(tuple,result['missing'])))==len(result["missing"])
assert all(len(p)==3 and all(type(i) is int and 0<=i<24 for i in p) for p in result['missing'])
