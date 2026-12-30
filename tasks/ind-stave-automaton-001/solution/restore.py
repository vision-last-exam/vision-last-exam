"""Recover latewood contacts from the inspection material alone."""
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import find_peaks


cv2.setNumThreads(1)


def seams(view, relief):
    # Estimate deflections at narrow tangential intervals. The negative is
    # top-lit, making the signed derivative centered on the wood ridge.
    rate = 22
    v = view.astype(float)
    if relief:
        score = gaussian_filter1d(v, .38*rate, axis=0, order=1)
    else:
        score = -gaussian_filter1d(v, .20*rate, axis=0)
    pts = []
    for cols in np.array_split(np.arange(v.shape[1]), 16):
        f = score[:, cols].mean(axis=1)
        peaks = find_peaks(f, distance=1.37*rate)[0]
        p = np.sort(peaks[np.argsort(f[peaks])[-10:]])
        if len(p) != 10:
            raise ValueError("check band count")
        # Vertex of a quadratic fit through the strongest three samples.
        delta = (f[p+1]-f[p-1])/(2*(2*f[p]-f[p-1]-f[p+1]))
        pts.append((p+delta+.5)/rate)
    pos = np.array([(u.mean()+.5)/v.shape[1] for u in
                    np.array_split(np.arange(v.shape[1]), 16)])
    return pos, np.array(pts)


def quadratic(u, z):
    # Protect isolated specks without suppressing measured curvature.
    design = np.stack((np.ones_like(u), u, u*u), 1)
    w = np.ones_like(z)
    for _ in range(4):
        e = np.einsum('nk,nl,ni->ikl', design, design, w)
        b = np.einsum('nk,ni,ni->ik', design, z, w)
        coef = np.linalg.solve(e, b[..., None])[..., 0].T
        w = np.minimum(1., .05/(1.e-8 + abs(z - design @ coef)))
    return coef


def breadth(v, center, order):
    # A Gaussian band after smoothing has effective variance sigma^2+t^2.
    # Compare a second derivative (optical) or a first derivative of the
    # odd raking-light signal. The latter is only an approximate derivative
    # of a Gaussian. Cross-validate its affine scale on other billets.
    slopes = []
    for sigma in [.25, .55]:
        response = gaussian_filter1d(v.astype(float), sigma*22, axis=0, order=order)
        index = np.rint(center).astype(int)
        slopes.append(response[index, np.arange(v.shape[1])[:, None]].mean(0))
    ratio = np.maximum(.01, slopes[0]/slopes[1])**(2./3.)
    return np.sqrt(np.clip((.55**2-ratio*.25**2)/(ratio-1.), .01, 1.))


def corner(im):
    # Recover the depth of the plane at each z, straighten in normalized
    # depth and trace the negative's ten transitions up to the lip.
    h = gaussian_filter1d((im > 36).sum(axis=1).astype(float), 1.75)
    grid = np.linspace(0., 1., 64)[None, :] * (h[:,None]-2.)
    v = cv2.remap(im, grid.astype('float32'),
                  np.indices(grid.shape)[0].astype('float32'), cv2.INTER_LINEAR)
    u, z = seams(v, True)
    a, b, c = quadratic(u, z)
    out = a + b + c
    for _ in range(3):
        depth = np.interp(22*out-.5, np.arange(len(h)), h)
        edge = .5 + (depth - .5) / (depth-2.) * 63. / 64. - 63./128.
        out = a + b*edge + c*edge**2
    x = (np.arange(v.shape[1])+.5)/v.shape[1]
    center = np.polynomial.polynomial.polyval(x, [a,b,c]).T * 22 - .5
    width = .88*breadth(v, center, 1) + .04
    return np.stack((out, depth/22, width))


def optical(im):
    u, z = seams(im, False)
    model = quadratic(u, z)
    # Refine the optical center along the full dark band, with a weighted
    # centroid update starting from the robust trace. Work in pixel units.
    x = (np.arange(im.shape[1]) + .5) / im.shape[1]
    center = np.polynomial.polynomial.polyval(x, model).T * 22 - .5
    grid = np.arange(-23, 24)[:,None,None]
    indices = np.rint(center).astype(int) + grid
    ii = np.arange(im.shape[1])[None, :, None]
    data = im[indices, ii].astype(float)
    dark = np.clip(np.percentile(data, 93, axis=0) - data, -10, 103)
    for _ in range(4):
        delta = indices - center
        weight = dark * np.exp(-.5*(delta/8.8)**2)
        center += (1.8 * np.sum(weight*delta, 0) / np.sum(weight, 0))
    y = (center+.5)/22
    # A local arc on a roughly cylindrical bole. Bound second order changes.
    raw = quadratic(x, y)
    radius = 35. + np.mean(y, 0)
    base = -32./radius
    bend = base + np.clip(.78*(raw[2]-base), -.21, .21)
    intercept, slope = np.polynomial.polynomial.polyfit(x, y-bend*x[:,None]**2, 1)
    return np.stack([intercept, slope, bend, breadth(im, center, 2)])


def terminals(folder):
    incoming, outgoing = [], []
    for page in range(24):
        view = cv2.imread(str(folder / f"relief-{page+1:02d}.jpg"), 0)
        for j in range(8):

            pair = []
            for side, a in enumerate([20, 127]):
                b = j*240 + a
                pair.append(corner(view[30:1218, b:b+93]))
            outgoing.append(pair)
    for pg in range(12):
        view = cv2.imread(str(folder / f"slips-{pg+1:02d}.jpg"), 0)
        for j in range(16):
            if len(incoming) < 191:
                u = j*200+12
                incoming.append(optical(view[30:1218, u:u+176]))
    return np.array(incoming), np.array(outgoing)


def gaps(foil, stave):
    # [witness, turn-over, corner type, stave] in mm.
    u = (stave[:, :, 1, :] - 5.) / 8.
    z = stave[:, :, 0, :]
    A, B, C, width = foil.transpose(1, 0, 2)[:, :, None, None, None, :]
    v = np.stack((u, 1-u), axis=0).transpose(0, 2, 1, 3)
    w = v.copy()
    w[:, 1] = 1-w[:, 1]
    err = A + w * (B + C*w) - z.transpose(1, 0, 2)
    thick = width - stave[:, :, 2, :].transpose(1, 0, 2)
    return np.mean(err**2, axis=-1)**.5, np.mean(thick**2, axis=-1)**.5

def chains(d, limit):
    # One triple per veneer, injective outgoing and incoming ports, no
    # subtours. N-1 edges on N vertices must give an open Hamiltonian path.
    n = d.shape[-1]
    choices = []
    for slip in d:
        options = []
        for flip, pair in enumerate(slip):
            left, right = [np.flatnonzero(row <= limit).tolist() for row in pair]
            options.extend((i, j, flip) for i in left for j in right if i != j)
        choices.append(options)
    used_out, used_in = {}, {}
    steps = {}

    def extend(remaining):
        if not remaining:
            start, = set(range(n)).difference(used_in)
            order = [start]
            while order[-1] in used_out:
                order.append(used_out[order[-1]])
            assert len(order) == n
            yield order, [steps[k] for k in range(n-1)]
            return
        total = n*n*2+1
        viable_in, viable_out = set(), set()
        for k in remaining:
            free = [(i,j,f) for i,j,f in choices[k]
                    if i not in used_out and j not in used_in]
            if not free:
                return
            for i,j,f in free:
                viable_in.add(j)
                viable_out.add(i)
            if len(free) < total:
                total = len(free)
                opts = free
                key = k
        if min(len(viable_in), len(viable_out)) < len(remaining):
            return
        for i,j,f in opts:
            end = j
            while end in used_out:
                end = used_out[end]
            if end == i:
                continue
            used_out[i] = j
            used_in[j] = i
            steps[key] = (i,j,f)
            yield from extend(remaining - {key})
            del used_out[i], used_in[j], steps[key]
    yield from extend(set(range(n-1)))


def rack(folder):
    # On the face-on view a single bright brass cap occupies one of the
    # two ends of each dark slot. Use equal patches well inside those caps.
    video = cv2.VideoCapture(str(folder/'rack.mp4'), cv2.CAP_FFMPEG,
                             [cv2.CAP_PROP_N_THREADS, 1])
    readings = []
    try:
        for t in range(360):
            ok, im = video.read()
            assert ok
            if t % 15 != 7:
                continue
            for x in range(120, 1920, 240):
                lift = []
                for y in [249, 471]:
                    v = [im[y-8:y+8, x+i-8:x+i+8, 2].mean() for i in [-25,25]]
                    lift.append(v[1]-v[0])
                readings.append(lift)
    finally:
        video.release()
    return np.array(readings)


def draw(phases):
    # Merge the two independent follower event streams. A new dog can
    # hold the bar high without generating a fresh pawl stroke.
    x, y, heading, peak, first = 0, 0, 0, 0, 0
    moves = [(0,1), (1,0), (0,-1), (-1,0)]
    for k, row in enumerate(phases):
        channels = sorted(range(2), key=lambda r: int(row[r]))
        for r in channels:
            if k and phases[k-1, r] and not row[r]:
                continue
            if r == 0:
                heading = (heading+1)%4
            else:
                dx, dy = moves[heading]
                x, y = x+dx, y+dy
                if x*x+y*y > peak:
                    peak = x*x+y*y
                    first = k+1
    return dict(final=[x,y], peak2=peak, first=first)


def solve(path):
    d, width = gaps(*terminals(path))
    cost = np.maximum(d/.150, width/.075)
    signs = rack(path) > 0
    solutions = set()
    for order, _ in chains(cost, 1.):
        solutions.add(tuple(order))
    if len(solutions) != 1:
        raise ValueError("assembly not unique at inspection tolerances")
    return draw(signs[list(solutions.pop())])


if __name__ == '__main__':
    import sys
    import json
    from pathlib import Path
    workspace = Path(sys.argv[1])
    (workspace/'answer.json').write_text(json.dumps(solve(workspace))+'\n')
