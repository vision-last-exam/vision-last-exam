"""Cross-check panel provenance using native pixels and a direct label histogram."""
import cv2,numpy as np,collections,sys,hashlib
from pathlib import Path
from PIL import Image
cv2.setNumThreads(1)
def fp(x):return hashlib.sha256(x.tobytes()).hexdigest()
src,t=map(Path,sys.argv[1:3])
panels={}
thresholds=[]
for path in sorted((t/'environment/assets').glob('section*.png')):
 q=np.asarray(Image.open(path))
 number=int(path.stem[-2:])
 panels[fp(q)]=number
 counts=[]
 for th in range(40,121,5):
    n,_,st,cent=cv2.connectedComponentsWithStats((q<th).astype(np.uint8),8)
    a=st[1:,4]
    counts+= [int((q<th).sum()),int(a[(a>=15)&(a<=1300)].sum()),np.count_nonzero((a>=15)&(a<=1300))]
 thresholds.append(counts)
assert len(panels)==42
scores={};ignore=set()
for m in (src/'semantic_masks').glob('*_mask.npy'):
 tag=m.name[:-9]
 file=src/'images'/(tag+'.tiff')
 image=cv2.imread(str(file),cv2.IMREAD_UNCHANGED)
 assert image.shape==(2560,2560)
 norm=cv2.resize(image.astype(np.float32),(800,800),interpolation=cv2.INTER_AREA)
 num=panels[fp(np.clip(np.rint(4*norm+128),0,255).astype('uint8'))]
 mask=np.load(m,allow_pickle=False)
 raw=np.bincount(mask.reshape(-1),minlength=256)
 if raw[255]:ignore.add(num)
 def size(a):return int(cv2.countNonZero(a))

 def measure(r):
    return r[5]/(r[5]+r[6]) - r[7]/(r[7]+r[4])
 bases=[]
 for op in [lambda x:x,lambda x:cv2.erode(x,np.ones((3,3),np.uint8)),lambda x:cv2.dilate(x,np.ones((3,3),np.uint8)),lambda x:cv2.resize(x,(800,800),interpolation=cv2.INTER_NEAREST)]:
    areas={i:int(cv2.countNonZero(op((mask==i).astype(np.uint8))))for i in [4,5,6,7]}
    bases.append(measure(areas))
 scores[num]=bases
 print("panel",num,*[int(np.count_nonzero(mask==i))for i in (5,6,7,4)],bases[0])
assert len(scores)==42
for k in range(4):
 print(k,sorted([(scores[n][k],n)for n in scores],reverse=True)[:3])
winner=max(scores,key=lambda k:scores[k][0])
M=np.asarray(thresholds)
equal=(M.max(0)==M[winner-1])
print('unambiguous wins',np.sum(equal & (np.sum(M==M.max(0),axis=0)==1)),M.shape[1],'ignored code present',len(ignore))
print('winner ranks',np.sum(M>M[winner-1],axis=0)+1)
