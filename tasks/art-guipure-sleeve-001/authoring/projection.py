"""Audit centre-frame vector geometry, separately from the pixel decoder."""
from pathlib import Path
import sys,random,json,itertools
import numpy as np
from studio import motif

def project(p):
    rot=np.array([[8.,1.],[-1.,8.]])/np.sqrt(65)
    u,v=(p[:,:2]@rot).T
    rad=648*np.sqrt(65)/(2*np.pi)
    return np.column_stack(((rad+p[:,2])*np.sin(u/rad),v))@rot.T

def cross(x,y):
    return x[...,0]*y[...,1]-x[...,1]*y[...,0]

def n_cross(a,b):
    p=a[:-1,None]
    q=b[None,:-1]
    u=a[1:,None]-p
    v=b[None,1:]-q
    return int(np.count_nonzero((cross(u,q-p)*cross(u,q+v-p)<0)&(cross(v,p-q)*cross(v,p+u-q)<0)))

def gap(a,b):
    v=np.diff(b,axis=0)[None,:,:]
    w=a[:,None,:]-b[None,:-1,:]
    t=np.clip((v*w).sum(2)/np.maximum(1e-12,(v*v).sum(2)),0,1)
    return np.sqrt(((w-t[:,:,None]*v)**2).sum(2).min())
def main(file):
    job=json.loads(Path(file).read_text())
    rng=random.Random(job['seed']+9000)
    n=0
    separation=[]
    errors=[]
    for m,u in enumerate(job['units']):
        curves=motif(u,0,rng)
        silk=curves[curves[:,6]==3.85]
        starts=[0]+(1+np.nonzero((silk[:-1,3:6]!=silk[1:,:3]).any(1))[0]).tolist()+[len(silk)]
        arcs=[np.vstack([silk[i,:3],silk[i:j,3:6]]) for i,j in zip(starts,starts[1:])]
        for arm,side in enumerate(u['sides']):
            if side is None:continue
            traces={}
            for a in arcs[:6]:
                z=np.array([a[0,:2],a[-1,:2]])@np.linalg.matrix_power([[0,-1],[1,0]],arm)
                ends=tuple(sorted(np.rint(5.5+z[:,0]/42).astype(int)))
                traces[ends]=project(a)
            arcs=arcs[6:]
            assert set(traces)==set(tuple(sorted(v)) for v in side)
            for (p,a),(q,b) in itertools.combinations(traces.items(),2):
                interleave=int((p[0]<q[0]<p[1])!=(p[0]<q[1]<p[1]))
                count=n_cross(a,b)
                n+=count
                if count!=interleave:errors.append((m,arm,p,q,interleave,count))
                if not interleave:separation.append((min(gap(a,b),gap(b,a)),m,arm,p,q))
        assert not arcs
    print('Crossings',n,'deviations',len(errors),errors[:2])
    print('Minimum noncrossing distance',min(separation),'width',7.7)
if __name__=='__main__':main(sys.argv[1])
