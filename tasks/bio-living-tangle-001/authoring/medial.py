"""Check for independently visible, uninterrupted arcs and separated silhouettes.
This code has no access to the archive, the selection manifest or the scorer.
"""
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, label
from scipy.spatial.distance import cdist
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from skimage.morphology import skeletonize
from skimage.registration import optical_flow_ilk

def background(frames):
    f=frames.astype(float)
    return gaussian_filter(f,(0,4,4))-gaussian_filter(f,(0,.45,.45))

def follow(frames, xy, radius=4):
    h=np.clip(background(frames),0,65).astype(np.float32)/45
    path=np.zeros((11,len(xy),2))
    path[5]=xy
    err=np.zeros(path.shape[:2])
    def flow(a,b,x):
        v=optical_flow_ilk(a,b,radius=radius,num_warp=5,prefilter=True)
        return x+np.stack([map_coordinates(u,x[:,::-1].T,order=1,mode='nearest') for u in v[::-1]],axis=-1)
    for direction in (-1,1):
        for j in range(5+direction,5+direction*6,direction):
            i=j-direction
            path[j]=flow(h[i],h[j],path[i])
            back=flow(h[j],h[i],path[j])
            err[j]=np.maximum(err[i],np.linalg.norm(back-path[i],axis=1))
    return path,err

def inspect(image,xy,level):
    # Construct a medial graph of foreground. Suppress diagonal shortcuts
    # when an axial neighbor already joins the same pixels.
    mask=image>level
    lab,_=label(mask,structure=np.ones((3,3),int))
    sk=skeletonize(mask)
    sk[:2]=sk[-2:]=sk[:,:2]=sk[:,-2:]=0
    y,x=np.where(sk)
    q=np.stack([x,y],axis=1)
    d=cdist(xy,q)
    index=d.argmin(axis=1)
    hits=d.min(axis=1)
    labels=lab[y[index],x[index]]
    pos=np.full(sk.shape,-1)
    pos[y,x]=np.arange(len(y))
    a,b,v=[],[],[]
    for dx,dy in ((1,0),(0,1),(1,1),(1,-1)):
        idx=pos[y+dy,x+dx]
        ok=idx>=0
        if dx and dy:ok &= ~(sk[y+dy,x] | sk[y,x+dx])
        a.extend(np.where(ok)[0]);b.extend(idx[ok]);v.extend([np.hypot(dx,dy)]*int(ok.sum()))
    g=csr_matrix((v,(a,b)),shape=(len(y),len(y)))
    g+=g.T
    degree=np.diff(g.indptr)
    # An interior independent branch indicates an unresolved contact.
    # Instead of relabelling with diagonals, cut each incident edge.
    co=g.tocoo()
    ok=(degree[co.row]<3)&(degree[co.col]<3)
    chains=csr_matrix((co.data[ok],(co.row[ok],co.col[ok])),shape=g.shape)
    lengths=dijkstra(chains,indices=index,limit=37)[:,index]
    straight = np.zeros_like(lengths,dtype=np.uint8)
    full, pred = dijkstra(g,indices=index,limit=36,return_predecessors=True)
    # At a crossing, require both traversals to select the same continuation.
    # Test tangents over several pixel steps, with a margin over any side arm.
    def trace_arm(node,prev):
        path=[node]
        for _ in range(3):
            choices=g.indices[g.indptr[node]:g.indptr[node+1]]
            if len(choices)!=2:break
            prev,node = node, choices[0] if choices[0]!=prev else choices[1]
            path.append(node)
        return path
    def vec(i,j):
        d=q[j]-q[i]
        return d / max(np.linalg.norm(d),1)
    for i,j in zip(*np.where(np.triu((full[:,index]<=36)&(full[:,index]>=6)&np.isinf(lengths),1))):
        if max(hits[i],hits[j])>2:continue
        route=[index[j]]
        while route[-1]!=index[i]:route.append(pred[i,route[-1]])
        passed=True
        for k,node in enumerate(route):
            if degree[node] < 3:continue
            if k<3 or k+3>=len(route):
                passed=False
                break
            incoming,outgoing=[vec(node,route[l]) for l in (max(0,k-4),min(len(route)-1,k+4))]
            align=-np.dot(incoming,outgoing)
            if align<.69:
                passed=False
                break
            for other in g.indices[g.indptr[node]:g.indptr[node+1]]:
                if other in (route[k-1],route[k+1]):continue
                arm=trace_arm(other,node)
                if len(arm)<2:
                    passed=False
                    break
                side=vec(node,arm[-1])
                if max(-side@incoming,-side@outgoing)>align-.16:
                    passed=False
                    break
            if not passed:break
        if passed:straight[i,j]=straight[j,i]=1
    return hits,labels,lengths,straight

def examine(frames,xy):
    path,err=follow(frames,xy)
    signal=background(frames)
    data=[]
    for j in range(11):
        for level in (5,8,11,14):
            data.append(inspect(signal[j],path[j],level))
    n=len(xy)
    H,L,D,A=[np.array(a).reshape((11,4,-1)) for a in zip(*data)]
    return dict(xy=path,fb=err,hits=H,labels=L,dist=D.reshape(11,4,n,n),cross=A.reshape(11,4,n,n))
