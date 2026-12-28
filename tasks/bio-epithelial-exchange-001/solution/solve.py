"""Associate anonymous cell marks with pairwise distance records and walk the junctions."""
import argparse
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import dijkstra
from PIL import Image
from numpy.lib.stride_tricks import sliding_window_view
from collections import Counter, defaultdict
from itertools import combinations


def inputs(root):
    data = json.loads((root/'probes.json').read_text(encoding='utf-8'))
    frames = [np.asarray(Image.open(root/'frames'/f'{t:02d}.png'),np.float32) for t in range(32)]
    seeds = data['pairs']
    return frames,seeds,data['queries'],np.array(data['points'],int)


def square(im, xy, r):
    x,y = np.rint(xy).astype(int).T
    d = np.arange(-r,r+1)
    return im[(y[:,None,None]+d[None,:,None]).clip(0,im.shape[0]-1),
              (x[:,None,None]+d[None,None,:]).clip(0,im.shape[1]-1)]


def flow(a,b,xy,size=12,limit=6):
    n = 2*size+1
    f = square(a,xy,size)
    f -= f.mean((1,2),keepdims=True)
    g = square(b,xy,size+limit)
    def sums(p):
        u = np.pad(p.cumsum(1).cumsum(2),((0,0),(1,0),(1,0)))
        return u[:,n:,n:] + u[:,:-n,:-n] - u[:,n:,:-n] - u[:,:-n,n:]
    corr = np.einsum('bij,bxyij->bxy',f,sliding_window_view(g,(n,n),axis=(1,2)))
    corr /= np.sqrt(np.maximum(1,sums(g*g)-sums(g)**2/(n*n)))
    y,x = np.unravel_index(corr.reshape(len(xy),-1).argmax(1),corr.shape[1:])
    h = np.arange(len(xy))
    def refine(u,v,w):
        p = u[h,v,w]
        left,right = u[h,v,(w-1).clip(0)],u[h,v,(w+1).clip(None,2*limit)]
        return w-limit+(.5*(right-left)/(2*p-left-right+1e-5)).clip(-.5,.5)
    return np.stack([refine(corr,y,x),refine(corr.transpose(0,2,1),x,y)],1)


def track(frames,seeds,size=12,radius=4):
    pos=seeds.copy()
    paths=[pos]
    d=np.arange(-radius-2,radius+3)
    for a,b in zip(frames,frames[1:]):
        pred=pos+flow(a,b,pos,size)
        tile=square(b,pred,radius+2)
        base,top=np.percentile(tile,[10,82],axis=(1,2),keepdims=True)
        weight=1/(1+np.exp(np.clip(8*((tile-base)/np.maximum(1,top-base)-.42),-30,30)))
        dx,dy=(np.rint(pred)-pred).T
        x,y=dx[:,None,None]+d[None,None,:],dy[:,None,None]+d[None,:,None]
        move=np.zeros_like(pred)
        for _ in range(4):
            u=x-move[:,0,None,None]
            v=y-move[:,1,None,None]
            w=weight*np.maximum(0,1-(u*u+v*v)/radius**2)
            move=np.stack([(w*x).sum((1,2)),(w*y).sum((1,2))],1)/w.sum((1,2))[:,None].clip(1e-9)
        pos=pred+.6*move
        paths.append(pos)
    return np.stack(paths)


def boundary_cost(im, blur=.6, gain=2.9):
    x=gaussian_filter(im,blur)
    avg=gaussian_filter(x,8)
    sd=np.sqrt(np.maximum(16.,gaussian_filter(x*x,8)-avg**2))
    return np.exp((gain*(x-avg)/sd).clip(-4,6))


def partition(cost,xy):
    n,m=cost.shape
    lattice=np.arange(n*m).reshape(n,m)
    i=np.r_[lattice[:,:-1].ravel(),lattice[:-1].ravel()]
    j=np.r_[lattice[:,1:].ravel(),lattice[1:].ravel()]
    weight=cost.ravel()[i]+cost.ravel()[j]
    net=csr_matrix((weight,(i,j)),shape=(n*m,n*m))
    px,py=np.rint(xy).astype(int).T
    linear=px.clip(0,m-1)+py.clip(0,n-1)*m
    ids=np.zeros(n*m,dtype=int)
    ids[linear]=np.arange(1,len(linear)+1)
    _,_,sources=dijkstra(net,directed=False,indices=linear,min_only=True,return_predecessors=True)
    label=ids[sources]
    return label.reshape(n,m)


def edges(cost,xy):
    n,m=cost.shape
    lattice=np.arange(n*m).reshape(n,m)
    i=np.r_[lattice[:,:-1].ravel(),lattice[:-1].ravel()]
    j=np.r_[lattice[:,1:].ravel(),lattice[1:].ravel()]
    label=partition(cost,xy).ravel()
    change=label[i]!=label[j]
    a,b=label[i[change]],label[j[change]]
    base=len(xy)+1
    q,counts=np.unique(np.minimum(a,b)*base+np.maximum(a,b),return_counts=True)
    return np.column_stack((q//base,q%base,counts))


def follow(frames,observations,size=12,radius=4):
    """Each cell is anchored once. Propagate separately in the two time directions."""
    dates=observations[:,0].astype(int)
    paths=np.empty((len(frames),len(dates),2))
    for t in np.unique(dates):
        take=np.flatnonzero(dates==t)
        xy=observations[take,1:]
        paths[:t+1,take]=track(frames[t::-1],xy,size,radius)[::-1]
        paths[t:,take]=track(frames[t:],xy,size,radius)
    return paths


def markers(im,points,dist=7.1,scale=1.3):
    """Place anonymous seeds in unmarked dark interiors to prevent false contacts."""
    from scipy.ndimage import minimum_filter
    from scipy.spatial import cKDTree
    ratio=gaussian_filter(im,scale)/np.maximum(1,gaussian_filter(im,6))
    y,x=np.nonzero((ratio==minimum_filter(ratio,7))&(ratio<.8))
    background=np.stack([x,y],1)
    d=cKDTree(points).query(background)[0]
    return np.vstack([points, background[d>dist]])


def visible(im,p,blur=.85,gain=3.6,dist=7.6,scale=1.5):
    seeds=markers(im,p,dist,scale)
    pairs=edges(boundary_cost(im,blur,gain),seeds)
    return pairs[pairs[:,1]<=len(p)]


def contact_graph(rows):
    graph=defaultdict(set)
    for i,j,dist in rows:
        graph[int(i)].add(int(j))
        graph[int(j)].add(int(i))
    return graph


def ring(graph,a):
    sides=graph[a]
    links=[]
    for c,d in combinations(sorted(sides),2):
        if d not in graph[c]:
            continue
        opp=(graph[c]&graph[d])-{a}
        if len(opp)!=1:
            return None
        links.append((c,d,opp.pop()))
    if len(links)!=len(sides) or len(sides)<3:
        return None
    if set(Counter(i for c,d,b in links for i in (c,d)).values())!={2}:
        return None
    return tuple(links)


def consensus(graphs,a,lo,hi):
    color=Counter(ring(g,a) for g in graphs[lo:hi+1])
    color.pop(None,None)
    if color and color.most_common()[0][1]>(hi-lo+1)/2:
        return color.most_common()[0][0]
    obs=Counter((i,j) for g in graphs[lo:hi+1] for i in g for j in g[i] if i<j)
    vote=contact_graph([(i,j,w) for (i,j),w in obs.items() if 2*w>hi-lo+1])
    return ring(vote,a)


def fmt(i):
    return f'C{i:04d}'


def refined_centers(frames,paths,blur=.93,gain=16.,seed_gap=7.3):
    """Estimate geometric centroids, reducing the weight of boundary pixels."""
    from scipy.ndimage import minimum_filter, maximum_filter
    centers=[]
    for im,p in zip(frames,paths):
        seeds=markers(im,p,dist=seed_gap,scale=1.45)
        blurred=gaussian_filter(im,blur)
        light=blurred/np.maximum(1,gaussian_filter(im,6))
        cost=np.exp((gain*(light-1.)).clip(-12,24))
        seg=partition(cost,seeds)
        yy,xx=np.indices(im.shape)
        metric=np.array([[0,1,0],[1,1,1],[0,1,0]])
        inner=minimum_filter(seg,footprint=metric)==maximum_filter(seg,footprint=metric)
        weight=(.35+.65*inner)
        def total(v):
            return np.bincount(seg.ravel(),weights=(weight*v).ravel(),minlength=len(seeds)+1)[1:1+len(p)]
        c=np.stack([total(xx),total(yy)],axis=1)/total(1).clip(1)[:,None]
        bad=np.linalg.norm(c-p,axis=1)>4.
        c[bad]=p[bad]
        centers.append(c)
    return np.asarray(centers)


def observations(frames,points):
    paths=follow(frames,points)
    centers=[]
    for im,p in zip(frames,paths):
        seeds=markers(im,p,dist=7.6,scale=1.5)
        cost=boundary_cost(im,blur=.85,gain=3.6)
        seg=partition(cost,seeds)
        # A robust estimate of the interior centroid. Downweight ridges
        # and pixels far from the tracked center in a merged region.
        yy,xx=np.indices(im.shape)
        dx,dy=(np.stack((xx,yy),axis=2)-seeds[seg-1]).transpose(2,0,1)
        weight=1/(1+(cost/80)**1.1)
        weight*=np.clip((225-dx*dx-dy*dy)/80,0,1)
        def total(v):
            return np.bincount(seg.ravel(),weights=(weight*v).ravel(),minlength=len(seeds)+1)[1:1+len(p)]
        c=np.stack([total(xx),total(yy)],axis=1)/total(1).clip(1)[:,None]
        bad=np.linalg.norm(c-p,axis=1)>4
        c[bad]=p[bad]
        centers.append(c)
    centers=np.asarray(centers)
    shifts=[]
    for i,(a,b) in enumerate(zip(frames,frames[1:])):
        forward=flow(a,b,centers[i],size=9,limit=5)
        reverse=flow(b,a,centers[i+1],size=9,limit=5)
        shifts.append((forward-reverse)/2)
    return paths,refined_centers(frames,paths),np.asarray(shifts)




def hypotheses(records,centers,shifts,paths,top=45,weight=.5):
    """Score both cell identities and the start jointly for each distance sequence."""
    from scipy.spatial import cKDTree
    from functools import lru_cache
    import math
    @lru_cache(None)
    def vectors(value):
        # Positive x, unsigned y. The two axes remain distinct.
        result=[]
        for x in range(math.isqrt(value)+1):
            y=math.isqrt(value-x*x)
            if x*x+y*y==value:result.append((x,y))
        return np.asarray(result)
    k=records.shape[1]
    # Blend motion and location over time, downweighting fused segments.
    xy=centers.copy()
    for _ in range(6):
        pred=np.concatenate([xy[:1],xy[:-1]+shifts])
        past=np.concatenate([xy[1:]-shifts,xy[-1:]])
        c=1/(1+np.square(xy-centers).sum(2,keepdims=True)/2)
        xy=(c*centers+.3*(pred+past)+.03*paths)/(c+.63)
    edges=[]
    for t in range(33-k):
        a,b=cKDTree(xy[t]).query_pairs(106,output_type='ndarray').T
        swap=xy[t,a,0]>xy[t,b,0]
        edges.append(np.stack([np.where(swap,b,a),np.where(swap,a,b),np.full(len(a),t)],axis=1))
    a,b,t=np.vstack(edges).T
    diff=xy[t,b]-xy[t,a]
    tree=cKDTree(np.abs(diff))
    result=[]
    for record in records:
        initial=vectors(int(record[0]))
        loc=tree.query_ball_point(initial[initial[:,0]>=8],5.5)
        ind=np.unique(np.concatenate(loc)).astype(int)
        u,v,s=a[ind],b[ind],t[ind]
        score=np.zeros(len(ind))
        for h,value in enumerate(record):
            pred=xy[s+h,v]-xy[s+h,u]
            possible=vectors(int(value))
            if h==0:possible=possible[possible[:,0]>=8]
            err=np.square(np.abs(pred)[:,None,:]-possible).sum(2)
            choice=possible[err.argmin(1)]*np.where(pred<0,-1,1)
            score+=np.log1p(np.square(pred-choice).sum(1)/.4)
            if h:
                flow=shifts[s+h-1,v]-shifts[s+h-1,u]
                score+=weight*np.log1p(np.square(choice-last-flow).sum(1)/.8)
            last=choice
        order=np.argsort(score)[:top]
        result.append((score[order],u[order],v[order],s[order]))
    return tuple(np.stack(arr) for arr in zip(*result))


def assign(cost,left,right,start):
    from scipy.optimize import milp, LinearConstraint, Bounds
    from scipy.sparse import coo_matrix
    n,m=cost.shape
    col=np.arange(cost.size)
    row=np.r_[col//m,left.ravel()+n,right.ravel()+n]
    matrix=coo_matrix((np.ones(len(row)),(row,np.tile(col,3))),shape=(3*n,len(col))).tocsc()
    result=milp(cost.ravel(),integrality=1,bounds=Bounds(0,1),
                constraints=LinearConstraint(matrix,1,1),options={'mip_rel_gap':0.})
    if not result.success:raise ValueError('No complete association in shortlist')
    i=np.arange(n)
    j=result.x.reshape(n,m).argmax(1)
    return left[i,j],right[i,j],start[i,j]


def solve(root,archive=None):
    frames,pairs,queries,points=inputs(root)
    records=np.array([r['squared_distances'] for r in pairs])
    starts=np.asarray([q['A_last'] for q in queries.values()],float)
    back=track(frames[::-1],starts)[::-1]
    paths,centers,shifts=observations(frames,points)
    scores=hypotheses(records,centers,shifts,paths)
    left,right,t=assign(*scores)
    if archive:
        archive.mkdir(exist_ok=True,parents=True)
        for name,value in [('paths',paths),('centers',centers),('flow',shifts),
                           ('assignment',np.stack([left,right,t],axis=1))]:
            np.save(archive/(name+'.npy'),value)
        np.savez(archive/'hypotheses.npz',**dict(zip(['cost','left','right','start'],scores)))
    date={}
    index={}
    for row,u,v,start in zip(pairs,left,right,t):
        first,second=row['ids']
        date[first]=date[second]=int(start)
        index[first]=u
        index[second]=v
    paths=paths[:,[index[name] for name in sorted(index)]]
    graphs=[contact_graph(visible(im,p)) for im,p in zip(frames,paths)]
    answers={}
    for k,(query_id,probe) in enumerate(queries.items()):
        dist=np.linalg.norm(paths-back[:,k:k+1],axis=2)
        score=dist[0]+dist[-1]+np.median(dist,axis=0)
        a=int(score.argmin()+1)
        rings=[]
        for lo,hi in probe['windows']:
            links=consensus(graphs,a,lo,hi)
            if not links:
                raise ValueError(f'Unresolved ring at {query_id}')
            rings.append([[fmt(i) for i in link] for link in links])
        cells={fmt(a)}|{n for links in rings for triple in links for n in triple}
        answers[query_id]=dict(A=fmt(a),rings=rings,starts={n:date[n] for n in sorted(cells)})
    return answers


if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('root',type=Path,nargs='?',default=Path('/workspace'))
    cli.add_argument('--archive',type=Path)
    args=cli.parse_args()
    (args.root/'answer.json').write_text(json.dumps(solve(args.root,args.archive),indent=2)+'\n',encoding='utf-8')
