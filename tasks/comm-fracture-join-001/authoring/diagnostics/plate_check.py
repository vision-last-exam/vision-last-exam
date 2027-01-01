"""Reference-only registration. The article plate is not a solver input."""
from pathlib import Path as P
import hashlib,sys,cv2 as cv,numpy as np,json
t=P(__file__).resolve().parents[2]
src=P(sys.argv[1])
assert hashlib.sha256(src.read_bytes()).hexdigest()=='43f10b63cbdf1e817a6d2cb7de2bd2a15647b33b8d9a244d16660023e9c66a80'
cv.setNumThreads(1)
plate=cv.imread(str(src),0)
ims={f.stem:cv.imread(str(f),0) for f in sorted((t/'environment/assets').glob('*.png'))}
def compare(h,meth,norm):
    cv.setRNGSeed(127)
    keys,b=meth.detectAndCompute(plate,None)
    fits={}
    for k,im in ims.items():
        a,d=meth.detectAndCompute(im,None)
        m=cv.BFMatcher(norm,crossCheck=True).match(d,b)
        p=np.float32([a[u.queryIdx].pt for u in m])
        q=np.float32([keys[u.trainIdx].pt for u in m])
        f,inliers=cv.estimateAffinePartial2D(p,q,method=cv.RANSAC,ransacReprojThreshold=2.5,maxIters=8000)
        count=len(np.unique(np.round(q[inliers.ravel()!=0]),axis=0))
        fits[k]=(f,count)
    winner=max("ABCDEFGH",key=lambda k:fits[k][1])
    relative=cv.invertAffineTransform(fits['X'][0]) @ np.vstack((fits[winner][0],[0,0,1]))
    deg=float(np.degrees(np.arctan2(relative[1,0],relative[0,0]))%360)
    def bounds(k,thr):
        mask=(cv.medianBlur(ims[k],5)<thr).astype('uint8')
        mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,cv.getStructuringElement(cv.MORPH_ELLIPSE,(9,9)))
        labels,ids,stats,c=cv.connectedComponentsWithStats(mask)
        y,x=np.where(ids==1+stats[1:,4].argmax())
        u=fits[k][0][0]@np.vstack([x,y,np.ones_like(x)])
        return u.min(),u.max()
    out={}
    for thr in range(100,181,20):
        x=np.mean(bounds("X",thr))
        l,r=bounds(winner,thr)
        out[thr]=round(float((x-l)/(r-l)),6)
    return dict(method=h,counts={k:v[1] for k,v in fits.items()},winner=winner,deg=round(deg,3),fractions=out)
print(json.dumps([compare("AKAZE",cv.AKAZE_create(threshold=.0005),cv.NORM_HAMMING),
                  compare("SIFT",cv.SIFT_create(contrastThreshold=.02),cv.NORM_L2)],indent=2))
