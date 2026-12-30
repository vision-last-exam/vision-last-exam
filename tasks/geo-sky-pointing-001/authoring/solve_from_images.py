"""Solve geo-sky-pointing-001 from the files in WORKSPACE only.
usage: python3 solve_from_images.py WORKSPACE OUT.json
Steps: star centroids -> blind triangle matching against stars.csv while scanning the focal length ->
refined attitude per photo -> one zenith (and one constant camera roll) for all photos -> elevation, azimuth."""
import csv, glob, itertools, json, os, sys
from collections import defaultdict
import cv2
import numpy as np
from scipy import ndimage, optimize
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot

C = (511.5, 383.5)

def centroids(path):
    im = cv2.imread(path, 0).astype(float)
    q = im - ndimage.median_filter(im, 25)
    d = ndimage.gaussian_filter(q, 1)
    s = 1.48 * np.median(np.abs(d - np.median(d)))
    out = []
    for y, x in np.argwhere((d == ndimage.maximum_filter(d, 9)) & (d > 7 * s)):
        if 3 <= y < im.shape[0] - 3 and 3 <= x < im.shape[1] - 3:
            w = np.clip(q[y-2:y+3, x-2:x+3], 0, None)
            Y, X = np.mgrid[-2:3, -2:3]
            out.append((x + (w*X).sum()/w.sum(), y + (w*Y).sum()/w.sum(), w.sum()))
    return np.array(sorted(out, key=lambda t: -t[2]))

def rays(p, f, k=0.0):
    x, y = (p[:, 0]-C[0])/f, (p[:, 1]-C[1])/f
    s = 1 + k*(x*x + y*y)
    v = np.stack([x*s, y*s, np.ones_like(x)], -1)
    return v/np.linalg.norm(v, axis=1, keepdims=True)

def rotation(a, b):
    U, _, V = np.linalg.svd(b.T @ a)
    return U @ np.diag([1, 1, np.linalg.det(U @ V)]) @ V

def match(p, f, V, mag, full, nb=12, limit=6.0, tol=.0012):
    a, A = rays(p[:nb], f), rays(p[:40], f)
    W = V[mag < limit]
    pr = cKDTree(W).query_pairs(2*np.sin(.13), output_type='ndarray')
    dd = np.linalg.norm(W[pr[:, 0]] - W[pr[:, 1]], axis=1)
    o = np.argsort(dd); pr, dd = pr[o], dd[o]
    best = (0, None)
    for i, j, k in itertools.combinations(range(len(a)), 3):
        ds = [np.linalg.norm(a[u]-a[v]) for u, v in ((i, j), (i, k), (j, k))]
        if min(ds) < .02:
            continue
        L = []
        for d in ds:
            q = pr[np.searchsorted(dd, d-tol):np.searchsorted(dd, d+tol)]
            L.append(np.vstack([q, q[:, ::-1]]))
        second = defaultdict(list)
        for u, v in L[1]:
            second[u].append(v)
        third = set(map(tuple, L[2]))
        for u, v in L[0]:
            for w in second.get(u, ()):
                if (v, w) in third and np.linalg.det(a[[i, j, k]])*np.linalg.det(W[[u, v, w]]) > 0:
                    M = rotation(a[[i, j, k]], W[[u, v, w]])
                    n = int((full.query(A @ M.T)[0] < .0015).sum())
                    if n > best[0]:
                        best = (n, M)
        if best[0] >= min(12, .6*len(A)):
            break
    return best

def refine(p, M, f, V, full):
    z = np.array([f, 0.])
    for it in range(6):
        d, i = full.query(rays(p, *z) @ M.T)
        ok = d < (.002 if it < 2 else .0006)
        r = lambda q: ((rays(p[ok], q[0], q[1]) @ (Rot.from_rotvec(q[2:]).as_matrix() @ M).T - V[i[ok]])*2e5).ravel()
        s = optimize.least_squares(r, [*z, 0, 0, 0], x_scale=[1, .01, 1e-4, 1e-4, 1e-4], loss='soft_l1', f_scale=20).x
        M, z = Rot.from_rotvec(s[2:]).as_matrix() @ M, s[:2]
    return M, z, int(ok.sum())

def main(ws, out):
    rows = list(csv.DictReader(open(os.path.join(ws, 'stars.csv'))))
    ra, dec, mag = (np.array([float(r[c]) for r in rows]) for c in ('ra_deg', 'dec_deg', 'mag'))
    r, d = np.radians(ra), np.radians(dec)
    V = np.stack([np.cos(d)*np.cos(r), np.cos(d)*np.sin(r), np.sin(d)], -1)
    full = cKDTree(V)
    names = [os.path.basename(f)[:-4] for f in sorted(glob.glob(os.path.join(ws, 'sky_*.png')))]
    P = {n: centroids(os.path.join(ws, n + '.png')) for n in names}
    rich = max(names, key=lambda n: P[n][:3, 2].sum() * (len(P[n]) > 40))
    fov = max(np.arange(9, 16, .1), key=lambda a: match(P[rich], 512/np.tan(np.radians(a/2)), V, mag, full, nb=9, limit=5.6)[0])
    f = 512/np.tan(np.radians(fov/2))
    print('field of view from', rich, round(float(fov), 1))
    M = {}
    for n in names:
        k, m = match(P[n], f, V, mag, full)
        M[n], z, used = refine(P[n], m, f, V, full)
        print(n, 'stars matched', used, 'focal length', round(z[0], 1))
    X = np.array([M[n][:, 0] for n in names])          # horizontal image axis of every photo
    F = np.array([M[n][:, 2] for n in names])          # optical axis
    U = -np.array([M[n][:, 1] for n in names])         # image up
    zen = np.linalg.eigh(X.T @ X)[1][:, 0]
    zen *= np.sign((U @ zen).sum())
    s = optimize.least_squares(lambda q: X @ (q[:3]/np.linalg.norm(q[:3])) - np.sin(q[3])*np.sqrt(1-(F @ (q[:3]/np.linalg.norm(q[:3])))**2), [*zen, 0.]).x
    zen = s[:3]/np.linalg.norm(s[:3])
    print('zenith declination', round(float(np.degrees(np.arcsin(zen[2]))), 2), 'constant roll', round(float(np.degrees(s[3])), 2))
    east = np.cross([0, 0, 1], zen); east /= np.linalg.norm(east)
    north = np.cross(zen, east)
    res = {n: {'elevation_deg': round(float(np.degrees(np.arcsin(b @ zen))), 2),
               'azimuth_deg': round(float(np.degrees(np.arctan2(b @ east, b @ north)) % 360), 2)} for n, b in zip(names, F)}
    json.dump({'photos': res}, open(out, 'w'), indent=2)
    print(json.dumps(res, indent=1))

if __name__ == '__main__':
    main(*sys.argv[1:3])
