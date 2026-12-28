"""Recover anonymous cell identities and times from short pairwise distance sequences.

Run python authoring/independent.py assets --output answer.json [--archive diagnostics]
Requires numpy, scipy, pillow and scikit-image.
"""
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix
from scipy.special import ndtr
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from numpy.lib.stride_tricks import sliding_window_view
from scipy.ndimage import gaussian_filter, minimum_filter, label
from scipy.spatial import cKDTree
from skimage.segmentation import watershed


# Local normalized cross-correlation for the bidirectional trajectories.
def patches(image, points, radius):
    x, y = np.rint(points).astype(int).T
    offset = np.arange(-radius, radius+1)
    cols = np.clip(x[:,None] + offset[None,:], 0, image.shape[1]-1)
    rows = np.clip(y[:,None] + offset[None,:], 0, image.shape[0]-1)
    return image[rows[:,:,None], cols[:,None,:]]


def sums(a, width):
    x = np.pad(a.cumsum(1).cumsum(2), ((0,0),(1,0),(1,0)))
    return x[:,width:,width:] + x[:,:-width,:-width] - x[:,width:,:-width] - x[:,:-width,width:]


def optical_flow(prev, curr, xy, r=13, max_shift=5):
    n = 2*r+1
    block = patches(prev, xy, r)
    block -= block.mean((1,2), keepdims=True)
    power = np.square(block).sum((1,2), keepdims=True)
    target = patches(curr, xy, r+max_shift)
    variance = sums(target**2,n) - sums(target,n)**2/(n*n)
    square = sliding_window_view(target, (n,n), axis=(1,2))
    corr = np.einsum('bij,bxyij->bxy', block, square)
    corr /= np.sqrt(np.maximum(power * variance, 1.e-4))
    idx = np.arange(len(xy))
    y, x = np.unravel_index(corr.reshape(len(xy), -1).argmax(1), corr.shape[1:])
    peak = corr[idx, y, x]
    shift = np.stack((x,y),1).astype(float) - max_shift
    for axis, vol, a, b in ((0,corr,y,x), (1,corr.transpose(0,2,1),x,y)):
        left = vol[idx, a, np.maximum(0,b-1)]
        right = vol[idx, a, np.minimum(2*max_shift,b+1)]
        sub = .5*(right-left) / np.maximum(2*peak-left-right, 1.e-6)
        shift[:,axis] += np.where((b>0)&(b<2*max_shift), sub.clip(-.5,.5), 0.)
    return shift, peak


def recenter(image, points, radius=3.4):
    r = int(radius)+2
    region = patches(image, points, r)
    lo, hi = np.percentile(region, (15,85), axis=(1,2), keepdims=True)
    darkness = np.clip((hi-region)/np.maximum(1.,hi-lo), 0, 1)
    d = np.arange(-r,r+1)
    delta = np.rint(points)-points
    x = delta[:,0,None,None]+d[None,None,:]
    y = delta[:,1,None,None]+d[None,:,None]
    weight = darkness * np.clip(radius+.5-np.hypot(x,y), 0, 1)
    norm = np.maximum(weight.sum((1,2)),1.)
    centre = np.stack(((weight*x).sum((1,2)),(weight*y).sum((1,2))),1)
    return points + .75*centre/norm[:,None]


def trace_marks(frames, marks):
    """Extend all trajectories whose marked frame has already been visited.

    The backward sweep includes the focal points in the last image. Each
    displacement uses its own local image texture, never a spatial average of
    other labels, since other marks may be located in unrelated cell groups.
    """
    t = marks[:, 0].astype(int)
    if np.any((t < 0) | (t >= len(frames)) | (t != marks[:, 0])):
        raise ValueError('Invalid mark frame')
    path = np.full((len(frames), len(marks), 2), np.nan)
    path[t, np.arange(len(marks))] = marks[:, 1:]
    filtered = [gaussian_filter(frame, .65) for frame in frames]
    for step, times in ((1, range(len(frames)-1)), (-1, range(len(frames)-1, 0, -1))):
        for f in times:
            use = (f-t)*step >= 0
            if not np.any(use):
                continue
            xy = path[f, use]
            next_image = filtered[f+step]
            move, _ = optical_flow(filtered[f], next_image, xy)
            limit = np.array(next_image.shape[::-1])-1
            path[f+step, use] = recenter(next_image, xy+move).clip(0, limit)
    return path


def shared_edges(image, xy, labels):
    # Suppress extra contacts by providing anonymous markers for unseeded
    # dark cells far from any known seed, especially around the perimeter.
    scale = np.maximum(gaussian_filter(image,6),1.)
    low = gaussian_filter(image,1.45)/scale
    candidates = np.argwhere((low == minimum_filter(low, size=7)) & (low < .76))
    dist = cKDTree(xy).query(candidates[:,::-1])[0]
    markers = np.zeros(image.shape,dtype=np.int32)
    markers[tuple(candidates[dist>7.25].T)] = labels.max()+1
    markers[tuple(np.rint(xy[:,::-1]).astype(int).T)] = labels
    height = gaussian_filter(image, .82)/scale
    segmentation = watershed(height, markers)
    base = labels.max()+2
    codes = []
    for u,v in ((segmentation[:-1],segmentation[1:]),(segmentation[:,:-1],segmentation[:,1:])):
        use = (u!=v) & (u<base-1) & (v<base-1)
        i,j = u[use],v[use]
        codes.append(np.minimum(i,j)*base+np.maximum(i,j))
    pairs, counts = np.unique(np.concatenate(codes), return_counts=True)
    return np.column_stack((pairs//base,pairs%base,counts)).astype(np.int32)


def ring(names, path, tables, index, window, diagnostics):
    """Read consecutive neighbours around A and the other endpoint of each edge."""
    lo,hi = window
    xy = np.mean(path[lo:hi+1], axis=0)
    central = xy[index]
    a = index+1
    t = hi-lo+1
    # For each pair record the number of frames showing a contact and
    # the length accumulated in those frames, without filling absent edges.
    strength = {}
    for f in range(lo,hi+1):
        for i,j,length in tables[str(f)].tolist():
            for k,l in ((i,j),(j,i)):
                contacts = strength.setdefault(k,{})
                if l not in contacts:
                    contacts[l] = [0,0]
                contacts[l][0] += 1
                contacts[l][1] += length
    adjacent = [n for n,(hits,_) in strength.get(a,{}).items() if hits*2>t]
    if len(adjacent) < 3:
        return []
    pos = dict(enumerate(xy, 1))
    adjacent.sort(key=lambda n: np.arctan2(*(pos[n]-central)[::-1]))
    result = []
    for c,d in zip(adjacent,adjacent[1:]+adjacent[:1]):
        cn, dn = strength[c],strength[d]
        # The opposite triangle shares CD with ACD, so B meets both
        # C and D. Prefer persistent edges over a transient short edge.
        possibilities = (cn.keys() & dn.keys()) - {a}
        if not possibilities:
            possibilities = (cn.keys() | dn.keys()) - {a,c,d}
        if not possibilities:
            continue
        mid = (pos[c]+pos[d])*.5
        x,y = pos[d]-pos[c]
        normal = np.array([-y,x])
        def score(n):
            hc,lc = cn.get(n,(0,0))
            hd,ld = dn.get(n,(0,0))
            opposite = ((pos[n]-mid)@normal)*((central-mid)@normal)<0
            return (min(hc,hd),hc+hd,opposite,min(lc,ld),-np.linalg.norm(pos[n]-mid),-n)
        b = max(possibilities,key=score)
        first, second = sorted((c, d))
        triple = [names[n-1] for n in [first, second, b]]
        if diagnostics is not None:
            pairs = ((a, first), (a, second), (first, second), (b, first), (b, second))
            diagnostics.append(dict(
                triple=triple,
                support=[strength.get(i, {}).get(j, [0, 0]) for i, j in pairs],
                alternatives=len(possibilities)))
        result.append(triple)
    if diagnostics is not None:
        diagnostics.sort(key=lambda item: item['triple'])
    return sorted(result)


def frames_from(root):
    frames = []
    for t in range(32):
        with Image.open(root / f'{t:02d}.png') as im:
            frames.append(np.asarray(im.convert('L'), dtype=np.float32))
    return frames


def watershed_centers(args):
    f, image, path = args
    n=len(path)
    scale=np.maximum(gaussian_filter(image,6),1.)
    depth=gaussian_filter(image,1.45)/scale
    seeds=np.argwhere((depth==minimum_filter(depth,size=7))&(depth<.76))
    dist=cKDTree(path).query(seeds[:,::-1])[0]
    markers=np.zeros(image.shape,dtype=np.int32)
    markers[tuple(seeds[dist>7.25].T)]=n+1
    markers[tuple(np.rint(path[:,::-1]).astype(int).T)]=np.arange(1,n+1)
    height=gaussian_filter(image,.75)/scale
    seg=watershed(height,markers,watershed_line=True).ravel()
    area=np.bincount(seg,minlength=n+2)[1:n+1]
    y,x=np.indices(image.shape)
    centers=np.column_stack([np.bincount(seg,weights=z.ravel(),minlength=n+2)[1:n+1] for z in (x,y)])
    centers/=np.maximum(area[:,None],1)
    diff=centers-path
    norm=np.linalg.norm(diff,axis=-1)
    centers[(area<10)|(norm>3.8)] = path[(area<10)|(norm>3.8)]
    return f, centers, area


def extract(frames, points, dest):
    from concurrent.futures import ProcessPoolExecutor
    tracks = trace_marks(frames,points)
    if dest: np.save(dest/'tracks.npy',tracks)
    smooth = [gaussian_filter(im,.70) for im in frames]
    flow=[]
    for f, (i,j) in enumerate(zip(smooth,smooth[1:])):
        v1, _ = optical_flow(i,j,tracks[f],r=9,max_shift=4)
        v2, _ = optical_flow(j,i,tracks[f+1],r=9,max_shift=4)
        flow.append((v1-v2)*.5)
    flow=np.array(flow)
    if dest: np.save(dest/'flow.npy',flow)
    with ProcessPoolExecutor(4) as pool:
        table=list(pool.map(watershed_centers,[(f,im,xy) for f,(im,xy) in enumerate(zip(frames,tracks))]))
    centers=np.array([x[1] for x in table])
    area=np.array([x[2] for x in table])
    if dest:
        np.save(dest/'centers.npy',centers)
        np.save(dest/'area.npy',area)
    return tracks, centers, flow


def identify(path, targets, marks):
    """Find the persistent trace closest to each query, including at its mark."""
    indices = []
    margins = []
    for trace in targets.transpose(1, 0, 2):
        distance = np.linalg.norm(path-trace[:, None], axis=2)
        at_mark = distance[marks[:, 0].astype(int), np.arange(len(marks))]
        loss = at_mark + np.median(distance, axis=0) + distance[-1]
        best, runnerup = np.argsort(loss)[:2]
        indices.append(int(best))
        margins.append(float(loss[runnerup]-loss[best]))
    return indices, margins


def regularized_centers(centers, flow, tracks):
    # Solve a tridiagonal system for each cell, iteratively downweighting
    # transient mergers and poor optical displacements.
    x = tracks.copy()
    for i in range(6):
        w = 1 / (1 + np.square(x-centers).sum(2)/(.78 if i else 1.6)**2)
        v = .65 / (1 + np.square(np.diff(x,axis=0)-flow).sum(2)/.73**2)
        diagonal = w + .025
        diagonal[1:] += v
        diagonal[:-1] += v
        rhs = w[:,:,None]*centers + .025*tracks
        rhs[1:] += v[:,:,None]*flow
        rhs[:-1] -= v[:,:,None]*flow
        for t in range(1,len(x)):
            ratio = v[t-1]/diagonal[t-1]
            diagonal[t] -= ratio*v[t-1]
            rhs[t] += ratio[:,None]*rhs[t-1]
        x[-1] = rhs[-1]/diagonal[-1,:,None]
        for t in reversed(range(len(x)-1)):
            x[t] = (rhs[t]+v[t,:,None]*x[t+1])/diagonal[t,:,None]
    return x


def record_matrix(records):
    if isinstance(records[0],dict):
        records = [row['squared_distances'] for row in records]
    r = np.asarray(records,dtype=int)
    if r.ndim!=2 or r.min()<0:
        raise ValueError('Expected a matrix of nonnegative squared distances.')
    return r


def precompute(centers,flow,tracks):
    x = regularized_centers(centers,flow,tracks)
    res = np.linalg.norm(x-centers,axis=2)
    err = np.linalg.norm(np.diff(x,axis=0)-flow,axis=2)
    instability = np.minimum(1.,res/.90)
    instability[1:] = np.maximum(instability[1:],np.minimum(1.,err/1.45))
    instability[:-1] = np.maximum(instability[:-1],np.minimum(1.,err/1.45))
    sigma = .215 + .26*instability
    integer = np.rint(x).astype(np.int32)
    grid = np.arange(-2,3)
    offset = integer[:,:,:,None] + grid - x[:,:,:,None]
    s = sigma[:,:,None,None]
    prob = ndtr((offset+.5)/s)-ndtr((offset-.5)/s)
    # Index every near pair by its separation vector in its potential first
    # frame. One end of each vector lies at the leftmost of its two cells.
    time, left, right, vectors = [],[],[],[]
    for t,frame in enumerate(x):
        a,b = cKDTree(frame).query_pairs(101.,output_type='ndarray').T
        dx = frame[b,0]-frame[a,0]
        i,j = np.where(dx>0,a,b),np.where(dx>0,b,a)
        ok = np.abs(dx)>=3.
        i,j = i[ok],j[ok]
        time.append(np.full(len(i),t,dtype=np.int32))
        left.append(i)
        right.append(j)
        vectors.append(frame[j]-frame[i])
    time,left,right,vectors = [np.concatenate(v) for v in (time,left,right,vectors)]
    return dict(x=x,integer=integer,prob=prob,instability=instability,flow=flow,
                time=time,left=left,right=right,vectors=vectors)


def representations(r2):
    # All integer first-octant representations, with multiplicity removed.
    vals = np.unique(r2)
    out = {}
    for v in vals:
        x = np.arange(int(np.sqrt(v))+1)
        y = np.rint(np.sqrt(v-x*x)).astype(int)
        ok = (x>=y)&(x*x+y*y==v)
        if not ok.any():
            raise ValueError('Distance is not a sum of two integer squares.')
        out[int(v)] = np.stack((x[ok],y[ok]),axis=1)
    return out


def first_vectors(rep):
    v = np.vstack([rep,rep[:,::-1]])
    v = v[v[:,0]>=8]
    return np.unique(np.vstack((v,v*[1,-1])),axis=0)


def screen_row(a, b, t, obs, table, x):
    # Fold signed coordinate differences to the first octant, preserving
    # Euclidean distance to the nearest admissible integer vector.
    loss = np.zeros(len(a))
    for u,q in enumerate(obs):
        d = np.abs(x[t+u,b]-x[t+u,a])
        hi,lo = np.maximum(d[:,0],d[:,1]),np.minimum(d[:,0],d[:,1])
        e = np.full(len(a),np.inf)
        for dx,dy in table[q]:
            e = np.minimum(e,(hi-dx)**2+(lo-dy)**2)
        loss += np.log1p(e/.90)
    return loss


def shortlist(records,model,keep=64,radius=3.75):
    r = record_matrix(records)
    n,k = r.shape
    x = model['x']
    count = np.searchsorted(model['time'],len(x)-k+1)
    tree = cKDTree(model['vectors'][:count])
    table = representations(r)
    seeds = [first_vectors(table[obs[0]]) for obs in r]
    neighborhoods = tree.query_ball_point(np.vstack(seeds),radius,return_sorted=False)
    left,right,start = (np.empty((n,keep),dtype=np.int32) for _ in range(3))
    pos = 0
    for i,(obs,xy) in enumerate(zip(r,seeds)):
        idx = np.unique(np.concatenate(neighborhoods[pos:pos+len(xy)]).astype(int))
        pos += len(xy)
        if not len(idx):
            raise ValueError('No possible pair near the given distance.')
        a,b,t = [model[key][idx] for key in ('left','right','time')]
        score=screen_row(a,b,t,obs,table,x)
        take = min(len(score),keep)
        sub = np.argpartition(score,take-1)[:take]
        if take<keep:
            sub=np.resize(sub,keep)
        left[i],right[i],start[i] = a[sub],b[sub],t[sub]
    return left,right,start


def lattice_loss(records,model,left,right,start):
    r = record_matrix(records)
    table = representations(r)
    a,b,t = [z.ravel() for z in (left,right,start)]
    rows = np.repeat(np.arange(len(r)),left.shape[1])
    x,integer,prob,instability,flow = [model[key] for key in ('x','integer','prob','instability','flow')]
    score=np.zeros(len(a))
    prev=None
    # For each squared distance, compare each candidate's signed relative
    # position with its nearest exact integer displacement.
    vectors={}
    for key,rep in table.items():
        v=np.concatenate((rep,rep[:,::-1]))
        vectors[key]=np.unique(np.vstack((v,-v,v*[1,-1],v*[-1,1])),axis=0)
    for u in range(r.shape[1]):
        ids = r[:,u]
        vals = [vectors[q] if u else first_vectors(table[q]) for q in ids]
        seq = np.full((len(r),max(map(len,vals)),2),1.e5)
        for row,arr in enumerate(vals):
            seq[row,:len(arr)] = arr
        f=t+u
        pred = x[f,b]-x[f,a]
        candidates=seq[rows]
        err=np.square(candidates-pred[:,None]).sum(2)
        arg=err.argmin(1)
        nearest=candidates[np.arange(len(a)),arg].astype(int)
        residual = err[np.arange(len(a)),arg]
        # Exact 1-D convolution of the two endpoint rounding distributions.
        delta=nearest-(integer[f,b]-integer[f,a])
        index=delta[:,:,None]+np.arange(5)
        pa = prob[f,a]
        pb = np.take_along_axis(prob[f,b],index.clip(0,4),axis=2)
        exact=(pa*pb*((index>=0)&(index<=4))).sum(2).prod(1)
        bad = np.maximum(instability[f,a],instability[f,b])
        outlier = .04+.43*bad**2
        robust = .12/(1+residual/2.4)**2
        score -= np.log((1-outlier)*exact+outlier*robust+1.e-12)
        if prev is not None:
            movement = flow[f-1,b]-flow[f-1,a]
            score += .32*np.log1p(np.square(nearest-prev-movement).sum(1)/1.65)
        prev=nearest
    return score.reshape(left.shape)


def from_model(records,model,top=48):
    r=record_matrix(records)
    a,b,t=shortlist(r,model,keep=max(48,top))
    cost=lattice_loss(r,model,a,b,t)
    ix=np.argsort(cost,axis=1)[:,:top]
    return tuple(np.take_along_axis(z,ix,axis=1) for z in (cost,a,b,t))


def candidates(records,centers,flow,tracks,top=48):
    return from_model(records,precompute(centers,flow,tracks),top)


def assign(cost,left,right,start,time_limit=12.):
    n,h=cost.shape
    row=np.arange(n)
    if len(np.unique(np.r_[left[:,0],right[:,0]]))==2*n:
        return left[:,0],right[:,0],start[:,0]
    # Binary set partition. Each observation chooses one hypothesis and
    # every anonymous cell appears in exactly one of the selected pairs.
    m=n*h
    rr=np.r_[np.repeat(row,h),n+left.ravel(),n+right.ravel()]
    cc=np.tile(np.arange(m),3)
    mat=coo_matrix((np.ones(len(rr)),(rr,cc)),shape=(3*n,m)).tocsc()
    answer=milp((cost-cost.min(1,keepdims=True)).ravel(),integrality=1,
                bounds=Bounds(0.,1.),constraints=LinearConstraint(mat,1.,1.),
                options={'mip_rel_gap':0.,'time_limit':float(time_limit)})
    if not answer.success:
        raise RuntimeError('Could not certify a complete assignment: '+answer.message)
    chosen=answer.x.reshape(n,h).argmax(1)
    return left[row,chosen],right[row,chosen],start[row,chosen]


def build_edges(frames, tracks, needed):
    labels=np.arange(1,tracks.shape[1]+1,dtype=np.int32)
    return {str(i):shared_edges(frames[i], tracks[i], labels) for i in sorted(needed)}


def build_answer(data, assignment, tracks, tables, targets):
    left,right,start = assignment
    names = [None]*len(data['points'])
    first = {}
    for record,i,j,t in zip(data['pairs'],left,right,start):
        a,b = record['ids']
        names[i],names[j] = a,b
        first[a]=first[b]=int(t)
    if any(s is None for s in names) or len(first)!=len(names):
        raise ValueError('Invalid point assignment or repeated ID.')
    result = {}
    audit = {}
    marks=np.asarray(data['points'],dtype=int)
    indices, margins = identify(tracks, targets, marks)
    for (key,q),idx,margin in zip(data['queries'].items(),indices,margins):
        windows=[[] for _ in q['windows']]
        rings = [ring(names,tracks,tables,idx,w,log) for w,log in zip(q['windows'],windows)]
        ids={names[idx]} | {s for r in rings for triple in r for s in triple}
        starts={s:first[s] for s in sorted(ids)}
        result[key]=dict(A=names[idx],rings=rings,starts=starts)
        audit[key]=dict(point=idx,margin=margin,rings=windows)
    return result,audit


def solve(root,archive=None):
    data=json.loads((root/'probes.json').read_text(encoding='utf-8-sig'))
    records = data['pairs']
    points=np.array(data['points'],float)
    frames=frames_from(root/'frames')
    if archive: archive.mkdir(exist_ok=True,parents=True)
    tracks,centers,flow=extract(frames,points,archive)
    model=precompute(centers,flow,tracks)
    try:
        hypotheses=from_model(records,model,top=48)
        assignment=assign(*hypotheses)
    except RuntimeError:
        hypotheses=from_model(records,model,top=144)
        assignment=assign(*hypotheses,time_limit=45.)
    needed={t for q in data['queries'].values() for a,b in q['windows'] for t in range(a,b+1)}
    tables=build_edges(frames,tracks,needed)
    last=np.array([[len(frames)-1,*q['A_last']] for q in data['queries'].values()],float)
    targets=trace_marks(frames,last)
    result,audit=build_answer(data,assignment,tracks,tables,targets)
    if archive:
        np.save(archive/'assignment.npy',np.stack(assignment,axis=1))
        np.savez(archive/'hypotheses.npz',**dict(zip(['cost','left','right','start'],hypotheses)))
        np.savez(archive/'edges.npz',**tables)
        (archive/'diagnostics.json').write_text(json.dumps(audit,indent=2)+'\n',encoding='utf8')
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('assets',type=Path)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--archive',type=Path,help='Optional diagnostics directory')
    args=p.parse_args()
    answers=solve(args.assets,args.archive)
    args.output.write_text(json.dumps(answers,indent=2)+'\n',encoding='utf8')
