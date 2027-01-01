"""Solve ind-barcode-subpixel-001 from the images only.
usage: python3 solve_from_images.py WORKSPACE OUT.json
Model: ideal EAN-13 bars -> slanted/tapered/curved geometry -> Gaussian blur -> linear light level.
For a given geometry and blur, dynamic programming finds the exact best code over all digit strings with a
valid check digit. Decoding and refitting alternate from many starting positions and in both orientations."""
import glob, json, os, sys
from multiprocessing import Pool
import cv2
import numpy as np
from scipy import optimize
from scipy.special import erf as erf_

Lc=['0001101','0011001','0010011','0111101','0100011','0110001','0101111','0111011','0110111','0001011']
Rc=[''.join('10'[int(c)] for c in s) for s in Lc]; Gc=[s[::-1] for s in Rc]
PAR=['LLLLLL','LLGLGG','LLGGLG','LLGGGL','LGLLGG','LGGLLG','LGGGLL','LGLGLG','LGLGGL','LGGLGL']
def modules(d):
    d=[int(c) for c in d];s='101'
    for k,p in zip(d[1:7],PAR[d[0]]): s+=(Lc if p=='L' else Gc)[k]
    s+='01010'
    for k in d[7:]: s+=Rc[k]
    return np.array([int(c) for c in s+'101'],float)
SYM={'L':np.array([[int(c) for c in s] for s in Lc],float),'G':np.array([[int(c) for c in s] for s in Gc],float),'R':np.array([[int(c) for c in s] for s in Rc],float)}
def lin(g):
    w=np.array([.1,.4,.5]); return g.astype(float)@w
def fitimg(I):
    """I: 2-D crop; unknown lines: x_left(y)=a+b y ; x_right(y)=c+d y ; quad e : u = 95*(t+e*t*(1-t))"""
    h,w=I.shape;Y,X=np.mgrid[:h,:w];Y=(Y-(h-1)/2)
    return Y,X
def umap(p,Y,X):
    a,b,c,d,e,f=p;L=a+b*Y;Rr=c+d*Y;t=(X-L)/(Rr-L); return 95*(t+e*t*(1-t)+f*t*(1-t)*(1-2*t))
BINS=6
def prof(I,p,lo=-6,hi=101):
    Y,X=fitimg(I);u=umap(p,Y,X).ravel();k=np.floor((u-lo)*BINS).astype(int);n=(hi-lo)*BINS;ok=(k>=0)&(k<n)
    v=I.ravel();s=np.bincount(k[ok],v[ok],n);c=np.bincount(k[ok],minlength=n);s2=np.bincount(k[ok],v[ok]**2,n)
    return (np.arange(n)+.5)/BINS+lo,s/np.maximum(c,1),c,s2.sum()-(s*s/np.maximum(c,1)).sum()
def render(m,u,sg):
    e=np.flatnonzero(np.diff(np.r_[0,m,0]));sgn=np.diff(np.r_[0,m,0])[e]
    return .5*(sgn[:,None]*(1+erf_((u[None]-e[:,None])/sg/2**.5))).sum(0)
def cost_code(I,p,sg,m,full=False):
    u,v,c,within=prof(I,p); r=render(m,u,sg); A=np.stack([np.ones_like(u),u/95-.5,r,r*(u/95-.5)],1); W=np.sqrt(c)[:,None]
    co,*_=np.linalg.lstsq(A*W,v*W[:,0],rcond=None); res=(c*(v-A@co)**2).sum()
    return (res+within,co) if full else res+within
AL=np.vstack([SYM['L'],SYM['G']]);RS=SYM['R']
def dp(I,p,sg,co,top=True):
    """returns best (cost, code) and best with different code, given geometry, blur and intensity coefficients"""
    u,v,c,within=prof(I,p); A0=co[0]+co[1]*(u/95-.5);A1=co[2]+co[3]*(u/95-.5)
    # response matrix: bins x 95 modules
    j=np.arange(95);B=.5*(erf_((u[:,None]-j)/sg/2**.5)-erf_((u[:,None]-j-1)/sg/2**.5))
    g=np.zeros(95);g[[0,2,46,48,92,94]]=1; base=A0+A1*(B@g); w=c
    starts=[3+7*i for i in range(6)]+[50+7*i for i in range(6)]
    # contribution of each symbol in each cell
    Cn=[A1[:,None]*(B[:,s:s+7]@(AL if i<6 else RS).T) for i,s in enumerate(starts)]  # bins x nsym
    # cells partition bins: cell i covers u in [s-?, ...): split at boundaries, guards given to nearest cell
    edges=[-99]+[10+7*i for i in range(5)]+[47.5]+[57+7*i for i in range(5)]+[999]
    ns=[20]*6+[10]*6
    # pairwise-chain: bins in cell i depend on prev, cur, next
    U=[]
    for i in range(12):
        b=(u>=edges[i])&(u<edges[i+1]);r=(v-base)[b];W=w[b]
        pc=Cn[i-1][b] if i else np.zeros((b.sum(),1)); nc=Cn[i+1][b] if i<11 else np.zeros((b.sum(),1)); cc=Cn[i][b]
        # sum W (r - p - q - n)^2 expanded
        sq=lambda M:(W[:,None]*M*M).sum(0); x=lambda M,N:(W[:,None]*M).T@N
        T=(W*r*r).sum()+(sq(pc)-2*(W*r)@pc)[:,None,None]+(sq(cc)-2*(W*r)@cc)[None,:,None]+(sq(nc)-2*(W*r)@nc)[None,None,:]
        T=T+2*x(pc,cc)[:,:,None]+2*x(pc,nc)[:,None,:]+2*x(cc,nc)[None]; U.append(T)
    out=[]
    for d0 in range(10):
        par=[0 if q=='L' else 10 for q in PAR[d0]]
        # state (cur,next digit, checksum)
        def sl(i): return slice(par[i],par[i]+10) if i<6 else slice(0,10)
        wt=[3 if i%2==0 else 1 for i in range(12)]  # digits 2..13: weights 3,1,...; 13th weight 1
        F=np.full((10,10,10),1e18);bt=[]
        T=U[0][0][sl(0),sl(1)]
        for a in range(10): F[a,:,(d0+wt[0]*a)%10]=T[a]
        for i in range(1,12):
            T=U[i][sl(i-1),sl(i),:][:,:,sl(i+1)] if i<11 else U[i][sl(i-1),sl(i),:]
            N=np.full((10,10 if i<11 else 1,10),1e18);K=np.zeros(N.shape,int)
            for b in range(10):
                old=np.roll(F[:,b,:],wt[i]*b%10,axis=1)   # new checksum = old + w*b
                t=old[:,None,:]+T[:,b,:,None]; K[b]=t.argmin(0);N[b]=t.min(0)
            bt.append(K);F=N
        e=F[:,0,0]
        for last in np.argsort(e)[:3]:
            code=[last];nx=0;ck=0;cur=last
            for i in range(11,0,-1):
                pr=bt[i-1][cur,nx,ck]; ck=(ck-wt[i]*cur)%10; nx=cur;cur=pr;code.append(cur)
            out.append((e[last]+within,str(d0)+''.join(map(str,code[::-1]))))
    out.sort();return out
def coef(I,p,sg,m): return cost_code(I,p,sg,m,True)[1]
def solve1(I,R=1.6,st=.4,keep=6):
    """geometry start from the dark extent, alternate decode / refit"""
    h,w=I.shape;Y,X=np.mgrid[:h,:w]
    hi=np.percentile(I,95);D=np.clip(hi-I,0,None)
    # deskew: slope maximising column-profile variance
    best=max((( np.var(np.bincount(np.clip((X-b*(Y-(h-1)/2)).round().astype(int),0,w-1).ravel(),D.ravel(),w)/h)),b) for b in np.linspace(-.35,.35,71))[1]
    col=np.bincount(np.clip((X-best*(Y-(h-1)/2)).round().astype(int),0,w-1).ravel(),D.ravel(),w)/h
    th=.25*np.percentile(col,90);on=np.flatnonzero(col>th);x0,x1=on[0],on[-1]+0.
    g=np.zeros(95);g[[0,2,46,48,92,94]]=1
    cand=[]
    a0=hi;amp=-(hi-np.percentile(I,3))*1.1
    for da in np.arange(-R,R+.1,st):
        for dc in np.arange(-R,R+.1,st):
            for sg in(.7,1.):
                p=np.array([x0+da,best,x1+dc,best,0,0]);
                o=dp(I,p,sg,(a0,0,amp,0))[0];cand.append((o[0],o[1],p,sg))
    cand.sort(key=lambda t:t[0]);fin={}
    for c,code,p,sg in cand[:keep]:
        for _ in range(4):
            m=modules(code);f=lambda q:cost_code(I,q[:6],abs(q[6])+.2,m);z=np.r_[p,sg-.2]
            S=np.vstack([z]+[z+np.eye(7)[i]*t for i,t in enumerate((.3,.02,.3,.02,.02,.02,.2))])
            q=optimize.minimize(f,z,method='Nelder-Mead',options=dict(initial_simplex=S,maxiter=500,xatol=1e-3,fatol=.5)).x
            p,sg=q[:6],abs(q[6])+.2;co=coef(I,p,sg,m);o=dp(I,p,sg,co)[0]
            fin[o[1]]=min(fin.get(o[1],9e99),o[0])
            if o[1]==code: break
            code=o[1]
    return sorted((c,k) for k,c in fin.items())
def flat(I):
    """divide by the light level interpolated between the two margins"""
    n=max(3,I.shape[1]//16);l=np.percentile(I[:,:n],80);r=np.percentile(I[:,-n:],80)
    return I/np.linspace(l,r,I.shape[1])*200
def decode(f):
    im=cv2.imread(f).astype(float);J=lin(im);r=[];w=J.shape[1]
    tries=[(J,{}),(flat(im[:,:,2]),dict(R=3.6,st=.4,keep=20)),(flat(J[:,3:-3]),dict(R=3.6,st=.4,keep=20)),(flat(im[:,3:-3,2]),dict(R=6,st=.4,keep=30))]
    for I,kw in tries:
        r=[];tot=((I-I.mean())**2).sum()
        for flip in(0,1):
            s=solve1(I[::-1,::-1].copy() if flip else I,**kw); r+=[(c/tot,k,flip) for c,k in s]
        r.sort();o=[x for x in r if x[1]!=r[0][1] or x[2]!=r[0][2]]
        if o and o[0][0]>1.5*r[0][0]: break   # one reading clearly fits best
    return f,r[0],o[0] if o else None
def main(ws,out):
    fs=sorted(glob.glob(os.path.join(ws,'label_*.png')));res={}
    with Pool(int(os.environ.get('NPROC','4'))) as po:
        for f,a,o in po.imap(decode,fs):
            n=os.path.basename(f)[:-4];res[n]=a[1]
            print(n,a[1],'upside down' if a[2] else 'upright','next best code fits %.2f times worse'%(o[0]/a[0]) if o else '',flush=True)
    json.dump({'codes':res},open(out,'w'),indent=2)
if __name__=='__main__':
    main(*sys.argv[1:3])
