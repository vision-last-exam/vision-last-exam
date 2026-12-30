"""Recover end pairings as cut distances, allowing local alternatives."""
from pathlib import Path
import cv2
import numpy as np
from scipy.sparse.csgraph import shortest_path
cv2.setNumThreads(1)
def combos(s):
    if s==[]:
        yield []
        return
    a=s[0]
    for j,b in enumerate(s[1:],1):
        for c in combos(s[1:j]+s[j+1:]):
            yield [(a,b)]+c

pairs=np.array(list(combos(list(range(12)))),'i')
bits=(np.arange(12)[None,None,:]>pairs[:,:,0,None]) & (np.arange(12)[None,None,:]<=pairs[:,:,1,None])
I,J=np.triu_indices(12,k=1)
D=(bits[:,:,I]!=bits[:,:,J]).sum(1).astype('uint8')
index={r.tobytes():i for i,r in enumerate(D)}
assert len(index)==10395
Y,X=np.mgrid[77:248,:720].astype('f')
OUT=(abs(X-360)>256-.735*(Y-77))|(Y>240)
def foot(a,w,h):
    y,x=np.mgrid[-8:9,-8:9]
    return ((np.abs(x*np.cos(a)+y*np.sin(a))<=w) & (np.abs(y*np.cos(a)-x*np.sin(a))<=h)).astype('uint8')
st=[foot(a,2.2,6) for a in np.arange(12)*np.pi/12]

def field(im):
    im=im[77:248].astype('f')
    gray=im@np.array([.2,.4,.4],'f')
    sm=cv2.GaussianBlur(gray,(3,3),.65).astype('uint8')
    return np.maximum.reduce([cv2.erode(sm,ker) for ker in st])

def core(f):
    return [float(np.mean((p[:,:,1]-p[:,:,2]))) for x,y in [(388,332),(360,360),(332,332)] for p in [f[y-8:y+8,x-8:x+8]]]

def density(f):
    return float((f[77:99,110:610,0]>92).mean())

def dual(c,debug=False):
    # Cut out tiny false islands.
    n,lab,stats,cen=cv2.connectedComponentsWithStats(1-c)
    if n>1:
        c[(lab>0)&(stats[lab,4]<32)]=1
    dst,reg=cv2.distanceTransformWithLabels(c,cv2.DIST_L2,5,labelType=cv2.DIST_LABEL_CCOMP)
    xy=(360+np.arange(-6,6)*40).astype(int)
    val=reg[5,xy]
    n=reg.max()+1
    adj=np.full((n,n),100.,'f')
    counts=np.zeros((n,n),'f')
    for ax in [0,1]:
        m=np.diff(reg,axis=ax)!=0
        a,b=(slice(None,-1),slice(None)) if ax==0 else (slice(None),slice(None,-1))
        rows=reg[a,b][m]
        a,b=(slice(1,None),slice(None)) if ax==0 else (slice(None),slice(1,None))
        cols=reg[a,b][m]
        dist=(np.roll(dst,1,ax)+dst)[a,b][m]
        np.minimum.at(adj,(rows,cols),dist)
        np.add.at(counts,(rows,cols),1)
    cost=np.minimum(adj,adj.T)
    counts+=counts.T
    merit=np.minimum(counts,70)*np.exp(-np.abs(cost-7)*.15)
    colors=np.zeros(n,int)
    colors[val]=np.arange(12)%2*2-1
    conflict=(colors[val]!=np.arange(12)%2*2-1).sum()
    left=np.flatnonzero(colors==0)[1:]
    for j in range(len(left)):
        evidence=merit@colors
        evidence[colors!=0]=0
        r=1+np.abs(evidence[1:]).argmax()
        if abs(evidence[r])<.1:break
        colors[r]=-np.sign(evidence[r])
    for _ in range(4):
        change=(merit@colors)[left]*colors[left]
        if len(change)==0 or change.max()<=0:break
        colors[left[change.argmax()]]*=-1
    adj=(colors[None,:]!=colors[:,None]) & (cost<13)
    adj[val,np.roll(val,1)]=1
    adj|=adj.T
    ratio=(n-1-7)
    excess=adj.sum()//2-6-2*ratio
    d=shortest_path(adj.astype('f'),directed=False,indices=val)[:,val]
    if debug:print(n,val,conflict,excess,colors)
    return d[I,J],conflict,excess,ratio

def scan(file):
    # Register the two adjacent views approximately. Pitch, drum scale and
    # axis tilt can be read off the rim corners as the mount passes.
    cap=cv2.VideoCapture(str(file),cv2.CAP_FFMPEG,[cv2.CAP_PROP_N_THREADS,1])
    y,x=np.mgrid[-360:360,-360:360].astype('f')
    maps=[]
    for s in (216,-216):
        a=.99*(x+s)-.12*y
        u=836*np.sin(a/828)-a
        maps.append((640+x+s+.99*u,360+y-.12*u))
    left=None
    for i in range(96):
        ok,mid=cap.read()
        assert ok
        ok,right=cap.read()
        assert ok
        views=[mid[:,280:1000].astype('f')]
        for im,k in [(left,0),(right,1)]:
            if im is None:continue
            views.append(cv2.remap(im,*maps[k],cv2.INTER_LINEAR).astype('f'))
        yield views
        ok,left=cap.read()
        assert ok
    cap.release()

settings=[(77,0),(84,0),(90,0),(94,0),(90,1),(94,1),(98,1),(98,2),(102,2)]
def read_side(im):
    m=field(im)
    out=[]
    for t,w in settings:
        c=(m>t).astype('uint8')
        if w:
            c=cv2.dilate(c,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*w+1,)*2))
        c[OUT]=0
        d,conflict,excess,ratio=dual(c)
        out.append(index.get(d.astype('uint8').tobytes(),-1) if np.all(np.isfinite(d)) else -1)
    return out

def read(file):
    data=[]
    for views in scan(file):
        center=core(views[0])
        log=[]
        for a in range(4):
            f=np.rot90(views[0],a)
            dens=density(f)
            vals=[read_side(np.rot90(v,a)) for v in views] if dens>.25 else []
            log.append([dens,vals])
        data.append((center,log))
    return data

if __name__=='__main__':
    import sys,json
    p=Path(sys.argv[1])
    data=read(p/'drum.mp4')
    (p/'log.json').write_text(json.dumps(data))
