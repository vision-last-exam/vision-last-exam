"""Independent patch matching and reciprocal arc tracing. No labels or pair counts."""
import sys
from pathlib import Path
import json
from scipy.spatial.distance import cdist
from PIL import Image

import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates, percentile_filter


def _vec(theta):
    return np.stack((np.cos(theta), np.sin(theta)), axis=-1)


def _normal(unit):
    return np.stack((-unit[..., 1], unit[..., 0]), axis=-1)


def _sample(field, points):
    rc = np.moveaxis(points[..., ::-1], -1, 0)
    return map_coordinates(field, rc, order=1, mode="constant", cval=0.0,
                           prefilter=False)


def _tube(field, p, theta, flank):
    # Limit the benefit from an unusually dark intersection. A bright side
    # on BOTH sides is preferable, but do not require it in contact zones.
    off = _normal(_vec(theta)) * flank
    levels = _sample(field, np.stack((p, p - off, p + off)))
    core, left, right = np.clip(levels, 0, 1.12)
    return core - 0.20 * (left + right)


def _center(field, position, tangent):
    # Local quadratic interpolation across the ridge. Bound the transverse
    # correction so the probe cannot hop to an adjacent parallel worm.
    off = 0.85 * _normal(_vec(tangent))
    mid, a, b = _sample(field, np.stack((position, position - off,
                                       position + off)))
    shift = 0.5 * (b - a) / np.maximum(2 * mid - a - b, 0.20)
    return position + off * np.clip(shift, -0.48, 0.48)[..., None]


def _trace(field, points, look, rigidity, flank):
    n = len(points)
    theta = np.arange(32) * np.pi / 32
    s = np.array([-2.5, -1.25, 1.25, 2.5]) * look / 3.5
    offsets = s[:, None, None] * _vec(theta)[None]
    score = _tube(field, points[:, None, None] + offsets[None], theta, flank)
    axis = theta[np.argmax(np.mean(score, axis=1), axis=1)]
    pos = _center(field, points, axis)
    pos = np.repeat(pos, 2, axis=0)
    angle = np.repeat(axis, 2) + np.tile([0, np.pi], n)
    shape = field.shape
    live = np.ones(len(pos), dtype=bool)
    dim = np.zeros(len(pos), dtype=int)
    step = 1.25
    # Probe constant-curvature arcs, including both signs of curvature.
    # Local tangent adjustments and curvatures are in radians and rad/px.
    beta, k = np.meshgrid([-0.16, 0.0, 0.16], np.linspace(-0.36, 0.36, 13))
    beta, k = beta.ravel(), k.ravel()
    s = np.array([step, (look + step) * 0.5, look])
    excursion = k[:, None] * s
    chord = s * np.sinc(excursion / (2 * np.pi))
    mid_angle = beta[:, None] + excursion * 0.5
    end_angle = beta[:, None] + excursion
    regularizer = rigidity * (0.75 * beta ** 2 + 0.92 * k ** 2)
    path = [pos.copy()]
    lengths = np.zeros(len(pos), dtype=int)
    for _ in range(32):
        idx = np.flatnonzero(live)
        if not idx.size:
            break
        base = angle[idx, None, None]
        arc = pos[idx, None, None] + chord[..., None] * _vec(base + mid_angle)
        z = _tube(field, arc, base + end_angle, flank)
        energy = z @ np.array([0.40, 0.35, 0.25]) - regularizer
        choice = np.argmax(energy, axis=1)
        proposed = arc[np.arange(len(idx)), choice, 0]
        a = angle[idx] + end_angle[choice, 0]
        new = _center(field, proposed, a)
        strength = _sample(field, new)
        dim[idx] = np.where(strength < 0.34, dim[idx] + 1, 0)
        valid = ((dim[idx] < 2) & (strength > 0.12) &
                 (new[:, 0] > 1) & (new[:, 0] < shape[1] - 2) &
                 (new[:, 1] > 1) & (new[:, 1] < shape[0] - 2))
        live[idx] = valid
        pos[idx] = new
        angle[idx] = a
        lengths += live
        path.append(pos.copy())
    return np.stack(path, axis=1), lengths, _vec(axis)


def _reciprocal(path, lengths, axis, points):
    # Closest projection of each potential destination onto every traced
    # polyline, with soft alignment against the destination's own axis.
    n = len(points)
    v = np.diff(path, axis=1)
    ds = np.maximum(np.linalg.norm(v, axis=2), 1e-8)
    unit = v / ds[..., None]
    delta = points[None, None] - path[:, :-1, None]
    foot = np.einsum('abcd,abd->abc', delta, unit)
    foot = np.clip(foot, 0, ds[..., None])
    error = np.linalg.norm(delta - unit[:, :, None] * foot[..., None], axis=3)
    cosine = np.abs(unit @ axis.T)
    miss = np.maximum(error - 0.62, 0) / 0.93
    # Full support for alignment errors up to about 24 degrees.
    cost = miss ** 2 + 5 * np.maximum(0.91 - cosine, 0)
    cost[np.arange(v.shape[1])[None, :] >= lengths[:, None]] = np.inf
    cost = cost.reshape(n, -1, n)
    best = cost.argmin(axis=1)
    direction = best // v.shape[1]
    section = best % v.shape[1]
    r = np.arange(n)[:, None] * 2 + direction
    c = np.arange(n)[None, :]
    d = np.cumsum(ds, axis=1) - ds
    along = d[r, section] + foot[r, section, c]
    support = np.exp(-cost.min(axis=1))
    # If two independent probes took different branches of a loop, the
    # positions halfway along the supposed link should disagree.
    halfway = np.maximum(0, (section + 1) // 2)
    mid = path[r, halfway]
    drift = np.linalg.norm(mid - mid.transpose(1, 0, 2), axis=2)
    mismatch = np.maximum(drift - 1.6, 0) / 2.3
    mismatch += np.maximum(np.abs(along - along.T) - 2, 0) / 5
    out = np.sqrt(support * support.T) * np.exp(-mismatch ** 2)
    np.fill_diagonal(out, 0)
    return out


def variants(frames, xy):
    """Return (5,N,N) supports for alternative spatial scales/turn costs."""
    points = np.asarray(xy, dtype=float).reshape(-1, 2)
    if len(points) < 2:
        return np.zeros((5, len(points), len(points)))
    current = np.asarray(frames[len(frames) // 2], dtype=float)
    bg = percentile_filter(current, 75, size=11)
    bg = gaussian_filter(bg, 1.5)
    # Pixel-only normalization independent of how many marks the field has.
    scale = max(3.0, .75 * np.percentile(bg - current, 99))
    result = []
    for sigma, look, rigidity, flank in (
            (0.50, 3.5, 1.00, 2.2),
            (0.65, 4.3, 1.35, 2.4),
            (0.45, 2.9, 0.72, 1.9),
            (0.70, 3.7, 0.82, 2.2),
            (0.45, 4.0, 1.60, 2.0)):
        field = (bg - gaussian_filter(current, sigma)) / scale
        traces = _trace(field, points, look, rigidity, flank)
        result.append(_reciprocal(*traces, points))
    return np.stack(result)



def patch(img,xy):
    return map_coordinates(img,np.moveaxis(xy[...,::-1],-1,0),order=1,mode='nearest')

def move(before,after,xy,r):
    # Dense candidate displacement search with a weak slow-motion prior.
    def lattice(a):
        return np.array([(i,j) for i in range(-a,a+1) for j in range(-a,a+1)],float)
    offsets=lattice(r)
    weight=np.exp(-(offsets**2).sum(axis=1)/(r*r))
    weight/=weight.sum()
    kernel=patch(before,xy[:,None]+offsets)
    def choose(at,grid):
        pts=at[:,None]+grid
        diff=patch(after,pts[:,:,None]+offsets)-kernel[:,None]
        raw=np.sum(diff**2*weight,axis=-1)
        cost=raw+0.85*np.sum((pts-xy[:,None])**2,axis=-1)
        return pts[np.arange(len(at)),cost.argmin(axis=1)]
    return choose(choose(xy,lattice(4)),lattice(2)*.33)

def propagate(frames,xy,r):
    im=frames.astype(float)
    signal=np.clip(gaussian_filter(im,(0,4,4))-gaussian_filter(im,(0,.55,.55)),0,55)
    path=np.zeros((len(im),len(xy),2))
    path[5]=xy
    fb=np.zeros(path.shape[:2])
    for step in [-1,1]:
        for j in range(5+step,5+6*step,step):
            i=j-step
            path[j]=move(signal[i],signal[j],path[i],r)
            rev=move(signal[j],signal[i],path[j],r)
            fb[j]=np.maximum(fb[i],np.linalg.norm(rev-path[i],axis=1))
    return path,fb

def trace(frames,xy,r=3):
    path,fb=propagate(frames,xy,r)
    evidence=np.stack([variants([im],x) for im,x in zip(frames,path)])
    return path,fb,evidence


def solve(frames,marks):
    names=list(marks)
    xy=np.asarray(list(marks.values()),float)
    _,back,score=trace(frames,xy)
    trusted=back<=2.0
    joined=(score>=.60).sum(1)>=3
    link=(joined & trusted[:,:,None] & trusted[:,None,:]).sum(0)>=2
    link &= cdist(xy,xy)<=36.0
    if np.any(link.sum(1)>1):
        raise ValueError('Competing continuations')
    return dict(pairs=[[names[i],names[j]] for i,j in zip(*np.where(np.triu(link,1)))],
                singles=[names[i] for i in np.flatnonzero(~link.any(1))])

def main():
    root=Path(sys.argv[1])
    points=json.loads((root/'points.json').read_text(encoding='utf-8'))
    result={}
    for code,marks in points.items():
        frames=np.stack([np.array(Image.open(root/code/f'{t:02d}.png')) for t in range(11)])
        result[code]=solve(frames,marks)
    (root/'answer.json').write_text(json.dumps(result,indent=2)+chr(10),encoding='utf-8')

if __name__=='__main__':
    main()
