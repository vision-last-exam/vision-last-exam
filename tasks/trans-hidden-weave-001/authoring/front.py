import numpy as np,cv2,json
exec(open('stats.py').read().split("A=cross")[0])
T=''
V={'a':np.load('v7.npy',mmap_mode='r'),'b':np.load('v2.npy',mmap_mode='r')};bg={'a':cv2.imread('bg7.png')[:,:,::-1].astype(int),'b':cv2.imread('bg2.png')[:,:,::-1].astype(int)}
from calib import feats2
C=json.load(open('calib.json'))
for c,cam,Y,rng in(('a','7',540,(200,9000)),('b','2',1680,(200,9000))):
    R=cross(Y);k=C[cam];P=np.array(k['P']);X=[]
    for v,(t,l,lx) in R.items():
        if not(rng[0]<t<rng[1]) or l>5: continue
        i=int(round(t));f=V[c][i].astype(int);m=(np.abs(f-bg[c]).max(2)>32).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,7)));m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((4,6)))
        x,y=(feats2(np.array([lx]),np.array([Y-7.]),k['Y0'],k['S'])@P)[0]
        n,L,st,ce=cv2.connectedComponentsWithStats(m);j=[j for j in range(1,n) if 250<st[j,4]<1500 and np.hypot(*(ce[j]-(x,y)))<14]
        if len(j)!=1: continue
        j=j[0];q=np.argwhere(L==j);xl=np.percentile(q[:,1],2);yy=q[q[:,1]<=xl+4,0].mean();v_=(G[v][np.searchsorted(G[v][:,1],t)][8]) ;X.append((l,xl-(i-t)*-v_/10/.45*1.0,yy,v_))
    X=np.array(X);s,o=np.polyfit(X[:,2],X[:,1],1)
    for _ in range(5):
        r=X[:,1]-(s*X[:,2]+o);g=abs(r-np.median(r))<2.5*np.std(r);s,o=np.polyfit(X[g,2],X[g,1],1)
    r=(X[:,1]-(s*X[:,2]+o))*.45/X[:,3]
    print(c,len(X),'x = %.3f y + %.1f'%(s,o),'time residual s: pct 1,5,50,95,99',np.percentile(r[np.isfinite(r)],[1,5,50,95,99]).round(3),[round(float(np.median(r[X[:,0]==l])),3) for l in range(1,6)])
