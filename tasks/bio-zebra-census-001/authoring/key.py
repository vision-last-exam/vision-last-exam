import numpy as np,cv2 as cv,concurrent.futures as ft
from pathlib import Path
cv.setNumThreads(1)
root=Path('../environment/assets')
def load(t):
    return [cv.imread(str(root/('%s%02d.png'%(t,i))),0) for i in range(1,33 if t=='P' else 25)]
P=load('P')
Q=load('A')+load('B')
def feat(a):
    k,d=cv.SIFT_create(contrastThreshold=.025,edgeThreshold=15).detectAndCompute(a,None)
    return np.array([(p.pt[0],p.pt[1],p.size,p.angle) for p in k],'f'),np.sqrt(d/(d.sum(1,keepdims=True)+.01))
def comp(args):
    i,(k,d)=args
    vals=[]
    for j,(p,e) in enumerate(db):
        kee=(p[:,0]<440) if i<24 else (p[:,0]>160)
        b=p[kee]
        dist,idx=cv.batchDistance(d,e[kee],cv.CV_32F,K=2,normType=cv.NORM_L2)
        y=b[idx[:,0]]
        theta=(y[:,3]-k[:,3]+180)%360-180
        scale=y[:,2]/k[:,2]
        C=np.cos(np.radians(theta))*scale
        S=np.sin(np.radians(theta))*scale
        dx,dy=k[:,:2].T-[ [171],[126] ]
        u=y[:,0]-C*dx+S*dy;v=y[:,1]-S*dx-C*dy
        w=np.maximum(0,1-dist[:,0]/(dist[:,1]+.0001))**1.4
        ok=(np.abs(theta)<39)&(scale>.47)&(scale<2.1)&(w>.006)
        M=np.c_[u/46,v/46,theta/16,np.log(scale)/.28][ok].astype('f')
        if len(M)==0:vals.append([0,0]);continue
        dens=np.exp(-np.sum((M[:,None]-M[None,:])**2,2)*.5)@w[ok]
        vals.append([dens.max(),(w[ok]*dens).sum()**.5])
    return vals
def run(f,out):
    global db
    with ft.ThreadPoolExecutor(7) as pool:
        db=list(pool.map(feat,map(f,P)))
        kk=list(pool.map(feat,map(f,Q)))
        a=np.array(list(pool.map(comp,enumerate(kk))))
    np.save(out,a)
def white(a):
    z=a.astype('f')
    z-=cv.GaussianBlur(z,(0,0),10)
    return np.clip(128+70*z/np.sqrt(20+cv.GaussianBlur(z*z,(0,0),10)),0,255).astype('uint8')
if __name__=='__main__':
    run(lambda a:a,'direct')
    run(white,'white')
