import json,os,math,subprocess,re,sys
import numpy as np,cv2
from cat import parse,suninfo
D='strips';os.makedirs(D,exist_ok=True)
C=json.load(open('C.json'))
def meta(i):
    return {parse(q)['id'][:-1]:parse(q) for q in json.load(open(f'ode/{i:03d}.json'))}
def url(o):
    p=o['path'].strip().replace('LRO-L-LROC-2-EDR','LRO-L-LROC-3-CDR').replace('LROLRC_0','LROLRC_1').replace('E.IMG','C.IMG')
    return 'https://pds.lroc.im-ldi.com/data/'+p
def fwd(o,la,lo):
    """lat lon -> (line,samp) through corners bilinear (inverse solve)"""
    ura,uro,lra,lro_,lla,llo,ula,ulo=o['corners']
    f=lambda x:(x-lo+180)%360-180
    k=math.cos(math.radians(la))
    P=np.array([[f(ulo)*k,ula-la],[f(uro)*k,ura-la],[f(llo)*k,lla-la],[f(lro_)*k,lra-la]])
    s=t=.5
    for _ in range(20):
        w=np.array([(1-s)*(1-t),s*(1-t),(1-s)*t,s*t]);p=w@P
        ds=(1-t)*(P[1]-P[0])+t*(P[3]-P[2]);dt=(1-s)*(P[2]-P[0])+s*(P[3]-P[1])
        d=np.linalg.solve(np.stack([ds,dt],1),-p);s+=d[0];t+=d[1]
    # jacobian metres per pixel
    m=30323.
    J=np.stack([ds*m/o['samp'],dt*m/o['lines']],1) # columns: d(E,N)/dsamp , /dline
    return t*o['lines'],s*o['samp'],J
def strip(i,o,half=1500):
    fn=f"{D}/{i:03d}_{o['id']}.npz"
    if os.path.exists(fn):
        z=np.load(fn);return z['a'],z['l0'].item()
    la,lo=C[i][:2]
    L,S,J=fwd(o,la,lo)
    n=half/np.linalg.norm(J[:,1]);l0=int(max(0,L-n));l1=int(min(o['lines'],L+n))
    u=url(o)
    h=subprocess.run(['curl','-sL','-m','60','-r','0-5063',u],capture_output=True).stdout.decode('latin1')
    rb=int(re.search(r'RECORD_BYTES\s*=\s*(\d+)',h)[1]);im=int(re.search(r'\^IMAGE\s*=\s*(\d+)',h)[1]);ls=int(re.search(r'LINE_SAMPLES\s*=\s*(\d+)',h)[1])
    off=(im-1)*rb;bpl=ls*2
    b=subprocess.run(['curl','-sL','-m','400','-r',f'{off+l0*bpl}-{off+l1*bpl-1}',u],capture_output=True).stdout
    a=np.frombuffer(b[:len(b)//bpl*bpl],'<i2').reshape(-1,ls)
    np.savez_compressed(fn,a=a,l0=l0);return a,l0
def ortho(i,o,gsd=1.,half=1000,half_strip=1500,A=None):
    """north-up crop centred on the table coordinate (index geometry); A = 2x3 correction in output px (dst->src)"""
    a,l0=strip(i,o,half_strip)
    L,S,J=fwd(o,*C[i][:2]);Ji=np.linalg.inv(J)
    n=int(2*half/gsd)
    # out px (x,y) -> E,N ; E=(x-n/2)*gsd N=-(y-n/2)*gsd
    M=Ji@np.array([[gsd,0],[0,-gsd]]);t=np.array([S,L-l0])-M@np.array([n/2,n/2])
    M=np.hstack([M,t[:,None]])
    if A is not None:
        M=(np.vstack([M,[0,0,1]])@np.vstack([A,[0,0,1]]))[:2]
    im=a.astype(np.float32)
    s=np.sqrt(abs(np.linalg.det(M[:,:2])))
    if s>1.3: im=cv2.GaussianBlur(im,(0,0),0.45*s)
    return cv2.warpAffine(im,M,(n,n),flags=cv2.INTER_CUBIC|cv2.WARP_INVERSE_MAP,borderValue=np.nan)
def u8(x,lo=.5,hi=99.5):
    v=x[np.isfinite(x)&(x>0)];a,b=np.percentile(v,[lo,hi]);return np.uint8(np.clip((np.nan_to_num(x)-a)/(b-a),0,1)*255)
