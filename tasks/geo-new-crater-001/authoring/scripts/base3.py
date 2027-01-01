# tuned baseline inside the delivered crops: looser gate, smaller diameters, tolerance 8 px
from build import *
import base, base2
from base2 import *
T=json.load(open('media/truth.json'));i=int(sys.argv[1]);t=T[str(i)];X=json.load(open(f'out/x_{i}.json'));a,b=t['after'],t['before']
z=np.load(f'media/{i:03d}.npz');x0,y0,w=int(z['x0']),int(z['y0']),t['w']
A=np.load(f'out/{i:03d}_{a}_reg.npz')['Y'];B=np.load(f'out/{i:03d}_{b}_reg.npz')['Y']
q=cv2.transform(np.float32([[[x0,y0],[x0+w,y0],[x0+w,y0+w],[x0,y0+w]]]),cv2.invertAffineTransform(np.float32(X[a][1])))
M=cv2.fillPoly(np.zeros(A.shape,np.uint8),np.int32(q),1);p=[v+200+o for v,o in zip(pk[str(i)][:2],OFF[str(i)])]
ok=cv2.erode(M*np.uint8((A>0)&(B>0)),np.ones((31,31)))>0
B2,_=align(A,B);n_,m_=norm(A),norm(B2);Ds=[4.5,5.5,7,9,11,13.5]
ra=resp_all(n_,X[a][5],X[a][4],Ds);rb=resp_all(m_,X[b][5],X[b][4],Ds)
def loc(sc,name):
    s=np.where(ok,sc,-9).astype(np.float32);mx=(s==cv2.dilate(s,np.ones((7,7))))&(s>-5);ys,xs=np.nonzero(mx);o=np.argsort(-s[ys,xs]);d=np.hypot(xs[o]-p[0],ys[o]-p[1]);j=np.nonzero(d<8)[0];return name,(int(j[0])+1 if len(j) else None)
R=[]
for g0 in (.5,.6,.7):
    S1=np.full(n_.shape,-9,np.float32);S2=S1.copy();S3=S1.copy();S4=S1.copy()
    for j in range(len(Ds)):
        n1,a1=ra[j];ks=[k for k in range(len(Ds)) if abs(k-j)<=1]
        a0=np.max([dil(np.where(rb[k][0]>.3,rb[k][1],0),2) for k in ks],0);n0=np.max([dil(rb[k][0],2) for k in ks],0);G=n1>g0
        S1=np.maximum(S1,np.where(G,a1-a0,-9));S2=np.maximum(S2,np.where(G,a1-1.5*a0,-9));S3=np.maximum(S3,np.where(G&(n0<.5),a1,-9));S4=np.maximum(S4,np.where(G&(a1>.15),n1-n0,-9))
    R+=[loc(S,f'{k}@{g0}') for k,S in (('a-b',S1),('a-1.5b',S2),('a|n0<.5',S3),('dN',S4))]
r=[v for _,v in R if v];print(i,t['d_m'],w,'best',min(r) if r else None,R,flush=True)
