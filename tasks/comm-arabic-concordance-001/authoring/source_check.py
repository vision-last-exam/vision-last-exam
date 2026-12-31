"""Independent source-side check. Needs the two original crops and the public sheet. No key."""
import numpy as np,cv2 as cv,sys,json
from pathlib import Path as P
raw=cv.imread(str(P(sys.argv[1])/'folio.jpg'),0).reshape(32,160,16,96).transpose(0,2,1,3).reshape(512,160,96)
def read(f):
 page=cv.resize(cv.imread(str(P(sys.argv[2])/(f+'.jpg')),0),(1536,2560),interpolation=cv.INTER_AREA)
 return page.reshape(16,160,16,96).transpose(0,2,1,3).reshape(256,160,96)
def featurize(im):
 a=np.stack([cv.resize(u[4:-4,4:-4],(44,76),interpolation=cv.INTER_AREA) for u in im]).reshape(len(im),-1).astype(np.float32)
 a-=a.mean(1,keepdims=True)
 return a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1.e-6)
canon=featurize(np.concatenate([read('A'),read('B')]))
scores=featurize(raw)@np.concatenate([canon,canon[:,::-1]]).T
choice=scores.argmax(1)
best=np.partition(scores,-2,axis=1)[:,-2:]
grid=np.zeros((16,16,2),int)
for index,i in enumerate(choice):
 face,j=divmod(int(i)%512,256)
 r,c=divmod(j,16)
 grid[r,c if not face else 15-c,face]=index+1
print(json.dumps(dict(register=grid.tolist(),flip=(choice//512).tolist(),unique=len(set(choice%512)),weakest=float(best[:,1].min()),margin=float((best[:,1]-best[:,0]).min()))))
