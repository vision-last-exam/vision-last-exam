"""Solve phys-kikuchi-overlap-001 from the PNG files only.
usage: OMP_NUM_THREADS=1 NPROC=4 python3 solve_from_images.py WORKSPACE OUT.json   (about 12 minutes on 4 cores)
1. index the clean patterns with a kinematical band model and fit the shared pattern centre
2. merge them into one empirical master pattern using the cubic symmetry
3. fit every mixed pattern as a sum of two master-pattern projections"""
import glob,itertools,json,os,sys,time
from multiprocessing import Pool
import numpy as np
from PIL import Image
from scipy import ndimage,optimize
from scipy.spatial.transform import Rotation as R

LAM=0.08588; A=3.5236
def reflectors():
    out=[]
    for fam,w in (((1,1,1),1.0),((2,0,0),.8),((2,2,0),.6),((3,1,1),.45)):
        s=set()
        for p in itertools.permutations(fam):
            for sg in itertools.product((1,-1),repeat=3):
                v=tuple(a*b for a,b in zip(p,sg))
                if tuple(-x for x in v) not in s: s.add(v)
        for v in s:
            n=np.linalg.norm(v); out.append((*(np.array(v)/n),LAM*n/(2*A),w))
    return np.array(out)
REF=reflectors()
def dirs(pc,n=60):
    c=(np.arange(n)+.5)/n; x,y=np.meshgrid(c,c)
    d=np.stack([x-pc[0],pc[1]-y,np.full_like(x,pc[2])],-1)
    return (d/np.linalg.norm(d,axis=-1,keepdims=True)).reshape(-1,3)
def sim(Rs,D):
    """Rs (m,3,3) crystal->detector"""
    n=np.einsum('mij,kj->mki',Rs,REF[:,:3])
    s=np.abs(np.einsum('mki,pi->mkp',n,D)); t=REF[:,3][None,:,None]; soft=.006
    return np.einsum('mkp,k->mp',1/(1+np.exp((s-t)/soft*2)),REF[:,4])
def prep(P,bg,mask):
    q=P.astype(float)/np.maximum(bg.astype(float),1)
    m=mask.astype(float)
    def g(a,s): return ndimage.gaussian_filter(a*m,s)/np.maximum(ndimage.gaussian_filter(m,s),1e-3)
    q=g(q,.6)-g(q,6)
    return q
def nrm(a): a=a-a.mean(-1,keepdims=True); return a/np.linalg.norm(a,axis=-1,keepdims=True)
def hp(S,mask):
    n=60;m=mask.astype(float); S=S.reshape(-1,n,n)*m
    lo=ndimage.gaussian_filter(S,(0,6,6))/np.maximum(ndimage.gaussian_filter(m,6),1e-3)
    return (S/np.maximum(m,1e-3)-lo).reshape(-1,n*n)
def symops():
    S=[]
    for p in itertools.permutations(range(3)):
        for s in itertools.product([1,-1],repeat=3):
            m=np.zeros((3,3)); m[range(3),p]=s
            if np.linalg.det(m)>0:S.append(m)
    return np.array(S)
SY=symops()
TW=np.array([R.from_rotvec(np.pi/3*np.array(a)/3**.5).as_matrix() for a in ((1,1,1),(-1,1,1),(1,-1,1),(1,1,-1))])
def ang(M): return np.degrees(np.arccos(np.clip((np.trace(M,axis1=-2,axis2=-1)-1)/2,-1,1)))
def disor(a,b): return ang(np.einsum('ij,ik,skl->sjl',a,b,SY)).min()
def twin_dev(a,b):
    M=np.einsum('ij,ik,skl->sjl',a,b,SY); return min(ang(np.einsum('sij,kj->sik',M,t)).min() for t in TW)
def dictionary(n=60000,seed=0):
    q=R.random(n*24,random_state=seed).as_quat(); q=q[np.abs(q[:,3])>=np.abs(q[:,:3]).max(1)]
    a=np.sort(np.abs(q[:,:3]),1)
    ok=(a[:,2]<=(2**.5-1)*np.abs(q[:,3]))&(a.sum(1)<=np.abs(q[:,3]))
    return R.from_quat(q[ok][:n]).as_matrix()
def index_patterns(pats,bg,mask,pc,ndic=60000,top=8,verbose=False):
    D=dirs(pc);mk=mask.ravel()
    X=nrm(np.stack([prep(p,bg,mask).ravel()[mk] for p in pats]))
    dic=dictionary(ndic);B=[]
    for i in range(0,len(dic),1000):
        s=nrm(hp(sim(dic[i:i+1000],D),mask)[:,mk]); B.append((X@s.T).astype('f4'))
    B=np.hstack(B);out=[]
    for k,x in enumerate(X):
        o=np.argsort(-B[k]);c=[]
        for j in o[:400]:
            if all(disor(dic[j],dic[l])>4 for l in c): c.append(j)
            if len(c)>=top: break
        res=[]
        for j in c:
            f=lambda v:-(nrm(hp(sim((R.from_rotvec(v).as_matrix()@dic[j])[None],D),mask)[:,mk])@x)[0]
            r=optimize.minimize(f,np.zeros(3),method='Nelder-Mead',options=dict(initial_simplex=np.vstack([np.zeros(3),np.eye(3)*.03]),xatol=2e-4,fatol=1e-5,maxiter=150))
            res.append((-r.fun,R.from_rotvec(r.x).as_matrix()@dic[j]))
        res.sort(key=lambda t:-t[0]); alt=[r for r in res if disor(r[1],res[0][1])>3]
        out.append((res[0][1],res[0][0],alt[0][0] if alt else 0))
        if verbose: print(k,round(res[0][0],3),round(out[-1][2],3),flush=True)
    return out

ws,outf=sys.argv[1:3]
rd=lambda g:([os.path.basename(f)[:-4] for f in sorted(glob.glob(ws+'/'+g))],np.stack([np.asarray(Image.open(f)).astype(float) for f in sorted(glob.glob(ws+'/'+g))]))
cn,C=rd('clean_*.png');mn,Mx=rd('mix_*.png');A=np.concatenate([C,Mx])
bg=100*np.mean([p/p[20:40,20:40].mean() for p in A],0)  # screen background = mean of all patterns
mask=ndimage.binary_erosion(bg>bg.max()*.25,iterations=2,border_value=1);mk=mask.ravel()
raw=np.stack([prep(p,bg,mask) for p in A]);X=nrm(raw.reshape(len(A),-1)[:,mk]);XC,XM=X[:len(C)],X[len(C):]
hb=lambda a:(a[...,::2,::2]+a[...,1::2,::2]+a[...,::2,1::2]+a[...,1::2,1::2])/4
mh=(hb(mask.astype(float))==1).ravel()
sel=np.argsort(-raw[:len(C)].std((1,2)))[:4]
XC=np.concatenate([XC[sel],np.delete(XC,sel,0)]);C=np.concatenate([C[sel],np.delete(C,sel,0)]);A[:len(C)]=C
XH=nrm(hb(np.concatenate([raw[:len(raw)-len(Mx)][sel]])).reshape(4,-1)[:,mh])
DIC=dictionary(8000)
rot=lambda v:R.from_rotvec(v).as_matrix()
def scan(a):
    """from one pattern-centre guess and one clean pattern: coarse dictionary search, then refine orientation and pattern centre together"""
    pc,k=a;D=dirs(pc);B=[]
    d3=D.reshape(60,60,3);dh=(d3[::2,::2]+d3[1::2,::2]+d3[::2,1::2]+d3[1::2,1::2])/4;dh=(dh/np.linalg.norm(dh,axis=-1,keepdims=True)).reshape(-1,3)
    for i in range(0,len(DIC),1000):
        S=sim(DIC[i:i+1000],dh).reshape(-1,30,30);S=(S-ndimage.gaussian_filter(S,(0,3,3))).reshape(len(S),-1)[:,mh];B.append(nrm(S)@XH[k])
    B=np.concatenate(B);best=(0,None);c=[]
    for j in np.argsort(-B)[:400]:
        if all(disor(DIC[j],DIC[l])>4 for l in c): c.append(j)
        if len(c)>=5: break
    for j in c:
        r=optimize.minimize(lambda z:-(kin((rot(z[:3])@DIC[j])[None],dirs(np.array(pc)+z[3:]))@XC[k])[0]+max(0,np.abs(z[3:]).max()-.08)*10,np.zeros(6),method='Nelder-Mead',
            options=dict(initial_simplex=np.vstack([np.zeros(6),np.diag([.04]*3+[.03]*3)]),xatol=1e-3,fatol=1e-4,maxiter=260))
        if -r.fun>best[0]: best=(-r.fun,np.array(pc)+r.x[3:])
    return best
def kin(Rs,D): return nrm(hp(sim(Rs,D),mask)[:,mk])
def full(a): k,pc,nd=a;return index_patterns(A[[k]],bg,mask,pc,ndic=nd,top=8)[0]
def pccost(z,Rs,xs): D=dirs(z[:3]);return -sum((kin((rot(v)@r)[None],D)@x)[0] for r,x,v in zip(Rs,xs,z[3:].reshape(-1,3)))
class Master:
    def __init__(s,D,n=140,sm=.8): s.D=D[mk];s.n=n;s.sm=sm
    def uv(s,v): a=np.sort(np.abs(v),-1);return a[...,1]/a[...,2],a[...,0]/a[...,2]
    def build(s,X,Os):
        n=s.n;S0=np.zeros((n,n));S1=np.zeros((n,n))
        for x,O in zip(X,Os):
            u,v=s.uv(s.D@O);fu,fv=u*(n-1),v*(n-1);iu=np.minimum(fu.astype(int),n-2);iv=np.minimum(fv.astype(int),n-2);du,dv=fu-iu,fv-iv
            for a,b,w in((0,0,(1-du)*(1-dv)),(1,0,du*(1-dv)),(0,1,(1-du)*dv),(1,1,du*dv)): np.add.at(S0,(iu+a,iv+b),w*x);np.add.at(S1,(iu+a,iv+b),w)
        S0=S0+S0.T-np.diag(np.diag(S0));S1=S1+S1.T-np.diag(np.diag(S1));g=lambda a:ndimage.gaussian_filter(a,s.sm)
        s.A=g(S0)/(g(S1)+1e-3*S1.mean());return s
    def __call__(s,Rs):
        u,v=s.uv(np.einsum('pi,mij->mpj',s.D,Rs));return nrm(ndimage.map_coordinates(s.A,(np.stack([u,v])*(s.n-1)).reshape(2,-1),order=1).reshape(len(Rs),-1))
def nm(f,n,st,it): return optimize.minimize(f,np.zeros(n),method='Nelder-Mead',options=dict(initial_simplex=np.vstack([np.zeros(n),np.eye(n)*st]),xatol=3e-4,fatol=1e-5,maxiter=it))
def two(x,a,b):
    G=np.stack([a,b],1);co=np.linalg.lstsq(G,x,rcond=None)[0];return (G@co)@x if co.min()>0 else max((a@x)**2,(b@x)**2)
def mixed(k):
    x=XM[k];s=TD@x;c=[]
    for j in np.argsort(-s)[:3000]:
        if all(disor(dic[j],dic[l])>4 for l in c): c.append(j)
        if len(c)>=14: break
    rs=[rot(nm(lambda v:-(MP((rot(v)@dic[j])[None])@x)[0],3,.03,60).x)@dic[j] for j in c];pairs=[p for p in itertools.combinations(rs,2) if disor(*p)>5]
    for a in sorted(rs,key=lambda a:-(MP(a[None])@x)[0])[:3]:
        ta=MP(a[None])[0];q=TD-(TD@ta)[:,None]*ta;q/=np.linalg.norm(q,axis=1,keepdims=True);cc=[]
        for j in np.argsort(-(q@(x-(ta@x)*ta)))[:1500]:
            if disor(dic[j],a)>6 and all(disor(dic[j],dic[l])>4 for l in cc): cc.append(j)
            if len(cc)>=5: break
        pairs+=[(a,dic[j]) for j in cc]
    pairs.sort(key=lambda p:-two(x,*MP(np.stack(p))));fin=[]
    for a,b in pairs[:8]:
        r=nm(lambda z:-two(x,*MP(np.stack([rot(z[:3])@a,rot(z[3:])@b]))),6,.02,250);a,b=rot(r.x[:3])@a,rot(r.x[3:])@b;fin.append((-r.fun,disor(a,b)))
    fin.sort(reverse=True);oth=[f for f in fin if abs(f[1]-fin[0][1])>2];return fin[0],oth[0] if oth else (0,0)
if __name__=='__main__':
    t0=time.time();np_=int(os.environ.get('NPROC','4'))
    with Pool(np_) as po:
        grid=[(x,y,z) for x in(.4,.5,.6) for y in(.15,.25,.35,.45) for z in(.4,.5,.6,.7)]
        s=po.map(scan,[(g,k) for g in grid for k in range(4)],chunksize=1);s.sort(key=lambda t:-t[0])
        print([(round(v,3),p.round(3).tolist()) for v,p in s[:6]],round(time.time()-t0),flush=True);pc=s[0][1]
        for rnd in range(1):
            r=po.map(full,[(k,pc,12000) for k in range(len(C))],chunksize=1);b=np.argsort([-(t[1]-t[2]) for t in r])[:6]
            z=optimize.minimize(pccost,np.r_[pc,np.zeros(18)],args=([r[k][0] for k in b],XC[b]),method='Powell',options=dict(maxiter=4,xtol=1e-3,ftol=1e-5),bounds=[(p-.1,p+.1) for p in pc]+[(-.2,.2)]*18)
            pc=z.x[:3];print('pattern centre',pc.round(4),round(-z.fun/6,3),round(time.time()-t0),flush=True)
        r=po.map(full,[(k,pc,20000) for k in range(len(C))],chunksize=1)
    O=np.array([t[0] for t in r]);D=dirs(pc)
    for it in range(3):
        MP=Master(D).build(XC,O);O=np.array([rot(nm(lambda v:-(MP((rot(v)@o_)[None])@x)[0],3,.01,100).x)@o_ for o_,x in zip(O,XC)])
        q=[(Master(D).build(np.delete(XC,k,0),np.delete(O,k,0))(O[k][None])@XC[k])[0] for k in range(len(C))];print('leave-one-out correlation',np.round(q,2),flush=True)
    good=np.array(q)>.4;MP=Master(D).build(XC[good],O[good]);dic=dictionary(20000);TD=np.vstack([MP(dic[i:i+1000]) for i in range(0,20000,1000)]).astype('f4')
    with Pool(np_) as po: F=po.map(mixed,range(len(mn)),chunksize=1)
    for n,(a,b) in zip(mn,F): print(n,round(a[1],2),'fit',round(a[0],3),'next',round(b[0],3),round(b[1],1))
    json.dump({'angles_deg':{n:round(float(f[0][1]),2) for n,f in zip(mn,F)}},open(outf,'w'),indent=1);print('time',round(time.time()-t0))
