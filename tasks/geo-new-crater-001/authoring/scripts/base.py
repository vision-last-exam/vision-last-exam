# baselines: B1 ratio blobs, B2 sun-aware crater matched filter, after minus before
from nac import *
from t4 import xreg,energy,N
import glob
cv2.setNumThreads(4)
def norm(x):
    ok=np.float32(x>0);lp=cv2.GaussianBlur(x,(0,0),25)/np.maximum(cv2.GaussianBlur(ok,(0,0),25),.05)
    return np.where(ok>0,x/np.maximum(lp,1)-1,0).astype(np.float32)
def tmpl(D,az,inc):
    R=D/2;h=int(np.ceil(R*1.5));y,x=np.mgrid[-h:h+1,-h:h+1].astype(float);r=np.hypot(x,y)
    a=math.radians(az);s=np.array([math.sin(a),-math.cos(a)]) # toward the sun, image coords
    t=math.tan(math.radians(inc))
    slope=np.where(r<R,.8*r/R,0)          # parabolic d/D .2
    sh=-(x*s[0]+y*s[1])/np.maximum(r,1e-6)*slope*t # wall far from sun is bright
    sh=np.clip(sh,-1,1.5)
    sh=cv2.GaussianBlur(sh,(0,0),.7);sh-=sh.mean()
    return np.float32(sh)
def resp(x,az,inc):
    best=None
    for D in (6,8,10,13,17):
        T=tmpl(D,az,inc);h=T.shape[0]//2;n=T.size
        num=cv2.filter2D(x,-1,T);mu=cv2.blur(x,T.shape);sd=np.sqrt(np.maximum(cv2.blur(x*x,T.shape)-mu*mu,1e-9))
        ncc=num/(np.linalg.norm(T)*sd*math.sqrt(n));amp=num/np.linalg.norm(T)**2
        st=np.stack([ncc,amp,np.full_like(ncc,D)])
        if best is None:best=st
        else:best=np.where((ncc>best[0])[None],st,best)
    return best
def dil(x,r):return cv2.dilate(x,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)))
def ranks(sc,ok,p,tol=10,k=400):
    s=np.where(ok,sc,-9e9).astype(np.float32);m=(s==dil(s,6))&(s>-1e9);ys,xs=np.nonzero(m);o=np.argsort(-s[ys,xs]);xs,ys=xs[o],ys[o]
    d=np.hypot(xs-p[0],ys-p[1]);j=np.nonzero(d<tol)[0]
    return (int(j[0])+1 if len(j) else None),len(xs)
def run(A,B,p,ia,ib):
    """A after, B before registered on the same grid"""
    ok=cv2.erode(np.uint8((A>0)&(B>0)),np.ones((41,41)))>0
    out={}
    a,b=norm(A),norm(B)
    r=np.float32(np.log(np.clip((1+a)/np.maximum(1+b,.05),.2,5)))
    for s in (2,4,8):
        z=cv2.GaussianBlur(r,(0,0),s);z-=cv2.GaussianBlur(z,(0,0),6*s)
        out[f'ratio{s}']=ranks(np.abs(z),ok,p)[0]
    ra,rb=resp(a,ia[1],ia[0]),resp(b,ib[1],ib[0])
    na,nb=np.maximum(ra[0],0),dil(np.maximum(rb[0],0),4)
    aa,ab=np.maximum(ra[1],0),dil(np.maximum(rb[1]*(rb[0]>.4),0),4)
    out['dNCC'],n=ranks(na-nb,ok,p)
    out['dAMP']=ranks(np.where(na>.6,aa-ab,-1),ok,p)[0]
    out['nccXamp']=ranks(na*np.clip(aa,0,1)-nb*np.clip(ab,0,1),ok,p)[0]
    out['amp|nb<.5']=ranks(np.where((na>.7)&(nb<.5),aa,-1),ok,p)[0]
    out['amp|nb<.65']=ranks(np.where((na>.7)&(nb<.65),aa,-1),ok,p)[0]
    x,y=map(int,p);sl=np.s_[max(0,y-6):y+7,max(0,x-6):x+7]
    out['na']=round(float(na[sl].max()),2);out['nb']=round(float(nb[y-2:y+3,x-2:x+3].max()),2);out['ncr']=int(((na==dil(na,6))&(na>.7)&ok).sum())
    return out
if __name__=='__main__':
    pk={}
    for f in glob.glob('out/m_*.json'):pk.update(json.load(open(f)))
    S=json.load(open('sel.json'));ids=[int(x) for x in sys.argv[1].split(',')]
    for i,b,a,q in S:
        if i not in ids:continue
        X=json.load(open(f'out/x_{i}.json'));p=[v+200 for v in pk[str(i)][:2]]
        A=np.load(f'out/{i:03d}_{a}_reg.npz')['Y'];B=np.load(f'out/{i:03d}_{b}_reg.npz')['Y']
        try:print(i,C[i][4],b,a,json.dumps(run(A,B,p,(X[a][4],X[a][5]),(X[b][4],X[b][5]))),flush=True)
        except Exception as e:print(i,b,a,'ERR',repr(e)[:100],flush=True)
