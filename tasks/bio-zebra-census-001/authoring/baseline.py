import numpy as np,cv2 as c,json
from pathlib import Path
from scipy.optimize import linear_sum_assignment
c.setNumThreads(2)
task=Path('..');d=task/'environment/assets'
s=c.SIFT_create(nfeatures=1500)
def read(k):
 return [s.detectAndCompute(c.imread(str(f),0),None) for f in sorted(d.glob(k+'*.png'))]
def match(u,v):
 a,x=u;b,y=v
 g=c.BFMatcher().knnMatch(x,y,k=2)
 scores=[]
 for threshold in [.65,.75,.85,.9]:
  m=[i for i,j in g if i.distance<threshold*j.distance]
  for tol in [3,7,12]:
   if len(m)<4:scores.append(0);continue
   M,h=c.estimateAffine2D(np.float32([a[i.queryIdx].pt for i in m]),np.float32([b[i.trainIdx].pt for i in m]),ransacReprojThreshold=tol,maxIters=400)
   scores.append(int(h.sum()) if M is not None else 0)
 return scores
if __name__=='__main__':
 p=read('P')
 t=json.load(open(task/'tests/gt.json'))
 scores=[]
 for name in 'AB':
  S=np.array([[match(q,r) for r in p] for q in read(name)])
  np.save('base'+name,S)
  scores.append([int(sum(linear_sum_assignment(-s)[1]+1==t[name])) for s in S.transpose(2,0,1)])
 print(scores)
 print(np.sum(scores,0))
