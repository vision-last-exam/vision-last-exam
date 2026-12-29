"""Blind reconstruction for the folding rule.
Run python solve.py in /workspace with the supplied MP4 and JSON files.
Only Python, NumPy, SciPy and OpenCV are required. Set --diagnostics-only to
perform the fit and emit diagnostics without writing a submission.
"""
import cv2
import json
import csv
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
from scipy.spatial.transform import Rotation, Slerp
from scipy.special import expit
from scipy.interpolate import interp1d

cv2.setNumThreads(1)
D = json.load(open("takes.json"))
G = json.load(open("rig.json"))
K = np.array(G["K"])
K[:2, 2] += G["registration_offset_px"]
c = np.array(G["center_markers_mm"])
grid = np.arange(-150, 151)
time_offset_ms = 6.1


def video(r):
    v = cv2.VideoCapture(r + '.mp4')
    while True:
        ret, img = v.read()
        if not ret:
            break
        yield img

def poses(r, dt=0):
    d = D[r]
    m = np.array(d['M'])
    t, i = np.unique(d['depth_ms'], return_index=True)
    b = np.clip(np.array(d['rgb_ms']) + dt, t[0], t[-1])
    R = Slerp(t, Rotation.from_matrix(m[i, :, :3]))(b).as_matrix()
    T = interp1d(t, m[i, :, 3:], axis=0)(b)
    return np.concatenate([R, T], -1)

def transf(m, x):
    return np.atleast_2d(x) @ m[..., :3].swapaxes(-2, -1) + m[..., 3, None].swapaxes(-2, -1)

def proj(x, k=K):
    p = x @ k.T
    return p[..., :2] / p[..., 2:]

def joint(j):
    a = G['joints'][j]
    return map(np.array, [a['origin_mm'], a['axis'], a['marker_zero_mm']])

def move(j, q, x=None):
    o, a, p = joint(j)
    if x is None:
        x = p
    r = Rotation.from_rotvec(np.radians(np.asarray(q))[..., None] * a).as_matrix()
    return (x - o) @ r.swapaxes(-1, -2) + o

# Coarse likelihood from bright disks, dark bracket footprint and yellow rod samples.

def features(im, r):
    b, g, rgb = cv2.split(im.astype(np.float32))
    dark = r in ['R05', 'R07']
    y = 0.35 * b + 0.4 * g + 0.25 * rgb
    if dark:
        y = y * 1.22
    center = cv2.GaussianBlur(y, (7, 7), 1.55)
    width = 8
    ring = (cv2.boxFilter(y, -1, (17, 17)) * 289.0 - cv2.boxFilter(y, -1, (9, 9)) * 81.0) / 208.0
    contrast = center - ring
    marker = np.minimum(np.minimum((center - 75) / 95, contrast / 84), (258.0 - center) / 46) if not dark else np.minimum((center - 75) / 95, contrast / 84)
    marker = np.clip(marker, 0, 1.3)
    black = np.clip((104 - y) * 0.013, 0, 1)
    if not dark:
        yellow = np.clip((g - b - 25) * 0.012, 0, 1) * np.clip((g - 87) * 0.015, 0, 1)
    else:
        yellow = np.clip((g - b - 24) * 0.015, 0, 1) * np.clip((g - 50) * 0.025, 0, 1) * np.clip((rgb - 160) * 0.03, 0, 1)
    return (marker, black, yellow)

def avg(a, sig=1):
    return cv2.GaussianBlur(a, (0, 0), sig)

def sample(im, p):
    shape = p.shape[:-1]
    q = p.reshape(-1, 2)
    size = min(len(q), 30000)
    if len(q) > size:
        return np.concatenate([sample(im, q[i:i + size]) for i in range(0, len(q), size)]).reshape(shape)
    return cv2.remap(im, q.astype('f').reshape(-1, 1, 2), None, cv2.INTER_LINEAR).reshape(shape)

def initial(r):
    M = poses(r)
    P = proj(transf(M,c))
    oy,ox = np.mgrid[-10:11,-10:11]
    ofs = np.stack([ox,oy],axis=-1)
    delta = []
    for im,p in zip(video(r),P):
        f = sample(features(im,r)[0],p[:,None,None,:]+ofs)
        g = f.mean(0)-.003*(ox**2+(oy+(5 if r=="R02" else 2))**2)
        ind = np.unravel_index(g.argmax(),g.shape)
        u,v = ofs[ind]
        sel = np.maximum(g,0)**2*np.exp(-((ox-u)**2+(oy-v)**2)/14)
        delta.append((sel[...,None]*ofs).sum((0,1))/max(sel.sum(),1.e-9))
    rough = gaussian_filter1d(np.array(delta),.65,axis=0)
    rough[:,1] += 0.5 if r in ['R05','R07'] else 1.5
    return poses(r,4.),rough

def model(j):
    o, a, p = joint(j)
    clear = j == 'clear'
    dy = np.arange(18, 76 if clear else 104, 6)
    if clear:
        dy = np.r_[dy, np.arange(160, 206, 6)]
    bar = np.c_[o[0] + dy * (0.043 if clear else -0.043), o[1] + dy * (1 if clear else -1), np.ones_like(dy) * (-14 if clear else -10)]
    if clear:
        box = np.array([[x, y, z] for x in [8, 26, 38] for y in range(208, 266, 12) for z in [-3, 9]])
    else:
        box = np.array([[x, y, z] for x in [-6, 4] for y in range(-258, -172, 10) for z in [0, 12]])
    return (p, bar, box)

def scores(r, rough):
    M, ofs = rough
    pos = {}
    for j in G['joints']:
        p, bar, box = model(j)
        pos[j] = [move(j, grid, x) for x in (p, bar, box)]
    score = {j: [] for j in pos}
    for n, (im, m, d) in enumerate(zip(video(r), M, ofs)):
        mark, blk, yl = features(im, r)
        mark = cv2.dilate(mark, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
        mark = avg(mark, 1.6)
        blk = avg(blk, 2.0)
        yl = avg(yl, 2.0)
        for j in pos:
            p, bar, box = [proj(transf(m, x)) + d for x in pos[j]]
            clear = j == 'clear'
            w = sample(mark, p)
            y = sample(yl, bar).mean(1)
            b = sample(blk, box).mean(1)
            score[j].append(np.stack([y, b, *w.T]))
    return {j: np.array(v) for j, v in score.items()}

def dp(f, alpha=0.0099):
    x = np.arange(f.shape[1])
    penalty = alpha * (x[:, None] - x) ** 2
    z = f[0].copy()
    path = []
    for row in f[1:]:
        a = z[None, :] - penalty
        path.append(a.argmax(1))
        z = row + a.max(1)
    p = [z.argmax()]
    for a in path[::-1]:
        p.append(a[p[-1]])
    return np.array(p[::-1])

def decode(j, f):
    y, b, *w = f.transpose(1, 0, 2)
    if j == 'clear':
        a = y * 3.2 + b * 0.3 + w[0] + w[1] + w[2] * 0.65 + w[3] * 0.65
    else:
        a = y * 2.2 + b * 2.9 + np.sum(w, axis=0) * 0.7
    ix = dp(a)
    return (grid[ix], a[np.arange(len(a)), ix], a)

# The top reflectors sit on dark bases. Match a projected ellipse and a white disk
# by weighted normalized correlation. Use a disk-only template on the bracket.

def bright(im, r):
    b, g, x = cv2.split(im.astype(np.float32))
    if r in ['R05', 'R07']:
        return 0.12 * b + 0.45 * g + 0.43 * x
    return b * 0.47 + g * 0.27 + x * 0.26

def top_template(x, R):
    z = x[2]
    k = 532.0 / z
    dv = proj(x + R[:, 2] * -6.5) - proj(x)
    P = proj(x + R.T[:2] * 10.55) - proj(x)
    Q = P.T @ P + (np.eye(2) * k * 1.6) ** 2
    rad = round(k * 11.5)
    y, u = np.mgrid[-rad:rad + 1, -rad:rad + 1]
    ring = np.stack((u, y), -1) - dv
    dist = (ring @ np.linalg.inv(Q) * ring).sum(-1) ** 0.5
    base = expit((1 - dist) * 15.0)
    sphere = expit((5.75 - np.hypot(y, u) / k) * 2.2)
    w = 0.12 + 0.88 * np.maximum(base, sphere)
    t = 0.84 * (1 - base) + 0.08 * base
    t = t * (1 - sphere) + sphere * 0.94
    return (t.astype('f'), w.astype('f'))

def side_template(x, R):
    k = 532.0 / x[2]
    rad = round(k * 11.0)
    y, u = np.mgrid[-rad:rad + 1, -rad:rad + 1]
    dist = np.hypot(y, u) / k
    sphere = expit((5.75 - dist) * 2.0)
    return (sphere.astype('f'), expit((9.2 - dist) * 1.2).astype('f'))

def match(im, x, pos, R, top=True, sw=14):
    t, w = (top_template if top else side_template)(x, R)
    a = t.shape[0] // 2
    u, v = np.rint(pos).astype(int)
    if min(u, v, 639 - u, 367 - v) < -6:
        return (np.zeros((2 * sw + 1, 2 * sw + 1)) - 0.5, np.rint(pos))
    n = a + sw
    region = cv2.getRectSubPix(im, (2 * n + 1, 2 * n + 1), (float(u), float(v)))
    w /= w.sum()
    mean = (w * t).sum()
    t = t - mean
    sig = np.sqrt((w * t * t).sum())
    cc = cv2.matchTemplate(region, w * t / sig, cv2.TM_CCORR)
    mu = cv2.matchTemplate(region, w, cv2.TM_CCORR)
    s2 = cv2.matchTemplate(region ** 2, w, cv2.TM_CCORR) - mu ** 2
    resp = cc / np.sqrt(np.maximum(s2, 0) + 0.028)
    return (resp, np.rint(pos))

def find(m, x, pos, R, top=True, sw=14, delta=0.0):
    resp, p0 = match(m, x, pos, R, top, sw)
    y, u = np.mgrid[-sw:sw + 1, -sw:sw + 1]
    xx = u + (p0[0] - pos[0])
    yy = y + (p0[1] - pos[1])
    q = resp - delta * (xx ** 2 + yy ** 2)
    i, j = np.unravel_index(np.argmax(q), q.shape)
    w = np.exp((resp - resp.max()) * 38 - ((u - u[i, j]) ** 2 + (y - y[i, j]) ** 2) / 8)
    w /= w.sum()
    return (pos + [(w * xx).sum(), (w * yy).sum()], resp[i, j])

def center(r, rough):
    M, d = rough
    xy = []
    qs = []
    for i, (a, m, ofs) in enumerate(zip(video(r), M, d)):
        im = bright(a, r) / 230
        x = transf(m, c)
        p = proj(x) + ofs
        obs, q = zip(*[find(im, t, l, m[:, :3], True, sw=6, delta=0.008) for t, l in zip(x, p)])
        xy.append(obs)
        qs.append(q)
    return (np.array(xy), np.array(qs))

# Small field-dependent registration correction inferred from the plate residuals.
# The estimate is also rerun with reduced corrections to gauge sensitivity.
def warp(x, fraction=1.0):
    p = proj(x)
    u,v,z = p[...,0]-318, p[...,1]-136, (1-760/x[...,2])*760
    return p + fraction*np.stack([.0076*u-.00415*v+.00601*z,
                                  .00212*u+.00396*v-.00433*z], axis=-1)
fraction = 1.0
def corr(x):
    return warp(x,fraction)


def views(m, j, q):
    o, a, p = joint(j)
    v = -m[:, :3].T @ m[:, 3] - o
    vr = Rotation.from_rotvec(np.radians(q) * a).as_matrix()
    eye = vr.T @ v - (p.mean(0) - o)
    return (eye / np.linalg.norm(eye), m[:, :3] @ vr)

def weights(j, v, val):
    x, y, z = v.T
    if j == 'clear':
        w = expit((val - 0.59) * 35) * np.array([1.0, 1.0, 0.07, 0.07])
    else:
        w = expit((val - 0.33) * 35) * np.stack([expit((x + 0.3) / 0.07) * 0.5, 0.05 + 0 * x, expit((x + 0.3) / 0.07) * 0.6, expit((0.4 - x) / 0.08) * 1.0], 1)
    return w

def predict(m, d, j, params, depth=12):
    o, a, p = joint(j)
    pivot = o - a * (depth + o[2]) / a[2]
    nr = len(m)
    rot = Rotation.from_rotvec(np.radians(params[:, :1]) * a).as_matrix()
    B = np.array([np.r_[1.0, 0.0, -a[0] / a[2]], np.r_[0.0, 1.0, -a[1] / a[2]]])
    tilt = Rotation.from_rotvec(np.radians(params[:, 1:]) @ B).as_matrix()
    x = (p - pivot) @ (rot @ tilt).swapaxes(1, 2) + pivot
    return corr(transf(m, x)) + d[:, None, :]

def solve(r, j, m, d, obs, w, q, prior=(8, 3, 5), depth=12):
    P = np.stack([q, np.zeros_like(q), np.zeros_like(q)], 1).astype(float)
    T = P.copy()
    reg = 1.0 / np.array(prior) ** 2
    for it in range(5):
        pred = predict(m, d, j, P, depth)
        J = np.stack([(predict(m, d, j, P + e * 0.01, depth) - pred) * 100 for e in np.eye(3)], 3)
        res = obs - pred
        w0 = w / (1.0 + np.sum(res ** 2, axis=2) / (16 if it == 0 else 4 if it < 3 else 2.5) ** 2)
        A = np.einsum('nkti,nktj,nk->nij', J, J, w0) + np.diag(reg)
        b = np.einsum('nkti,nkt,nk->ni', J, res, w0) - (P - T) * reg
        P += np.linalg.solve(A, b[..., None])[..., 0]
    return (P, np.linalg.inv(A))

# Local pose = nominal hinge rotation times a small out-of-plane tilt.
# The pivot is on the provided axis, near the physical ruler surface.

def geom(j, par, depth=15):
    o, a, p = joint(j)
    pivot = o - a * (depth + o[2]) / a[2]
    nr = len(par)
    rot = Rotation.from_rotvec(np.radians(par[:, :1]) * a).as_matrix()
    B = np.array([np.r_[1.0, 0.0, -a[0] / a[2]], np.r_[0.0, 1.0, -a[1] / a[2]]])
    tilt = Rotation.from_rotvec(np.radians(par[:, 1:]) @ B).as_matrix()
    return (pivot, rot @ tilt)

def project(m, d, par, g, j):
    pivot, Rot = geom(j, par)
    o, a, p = joint(j)
    h = np.array([18., 210. if j == 'clear' else 100.])
    x, z, b, e = g
    line = np.c_[o[0] + x + h * b / 100.0, o[1] + (h if j == 'clear' else -h), z + h * e / 100.0]
    return corr(transf(m, (np.r_[p, line] - pivot) @ Rot.swapaxes(1, 2) + pivot)) + d[:, None]

def residual(args, P, g, j):
    m, d, q, F, obs, W, pts, weight = args
    p = project(m, d, P, g, j)
    vec = p[:, 5] - p[:, 4]
    n = np.stack([vec[:, 1], -vec[:, 0]], 1) / np.linalg.norm(vec, axis=1)[:, None]
    off = ((p[:, 4, None] - pts) * n[:, None]).sum(2)
    return np.c_[(p[:, :4] - obs).reshape(len(p), 8), off]

# Robust bundle adjustment. Eliminate each frame block to solve the common
# line parameters with a four-dimensional Schur complement.
def optimizer(args, prior, scale, gj, j):
    m, d, q, F, obs, W, pts, weight = args
    n = len(q)
    P = F.copy()
    g = np.array(gj, dtype=float)
    G = g.copy()
    tgt = np.c_[q, np.zeros((len(q), 2))]
    reg = 1.0 / np.asarray(prior) ** 2
    rg = 1.0 / np.array([4.0, 6.0, 1.0, 3.0]) ** 2 * 4.0
    for it in range(10):
        y = residual(args, P, g, j)
        J = np.stack([(residual(args, P + e * 0.001, g, j) - y) * 1000 for e in np.eye(3)] + [(residual(args, P, g + e * 0.001, j) - y) * 1000 for e in np.eye(4)], 2)
        w = np.c_[np.repeat(W, 2, axis=1), weight * scale]
        w /= 1 + (y / (2.0 if it >= 3 else 4.0)) ** 2
        A = np.einsum('nki,nkj,nk->nij', J, J, w)
        B = -np.einsum('nki,nk,nk->ni', J, y, w)
        V = np.linalg.inv(A[:, :3, :3] + np.diag(reg))
        b = B[:, :3] - (P - tgt) * reg
        C = A[:, :3, 3:]
        Ct = C.transpose(0, 2, 1)
        E = (A[:, 3:, 3:] - Ct @ V @ C).sum(0)
        f = (B[:, 3:] - (Ct @ V @ b[:, :, None])[:, :, 0]).sum(0)
        dg = np.linalg.solve(E + np.diag(rg), f - (g - G) * rg)
        dp = (V @ (b - C @ dg)[:, :, None])[:, :, 0]
        P += dp
        g += dg
    return (P, g, y, w)

def detect(r, j, m, d, q, images):
    # Find peaks near each coarse reprojection. Side markers on the clear
    # box can be seen through it, so use its two distinctive top mounts.
    clear = j == 'clear'
    obs = np.zeros((len(q),4,2))
    values = np.full(obs.shape[:2],-1.)
    cams = []
    for i,(rgb,M,ofs,a) in enumerate(zip(images,m,d,q)):
        im = bright(rgb,r)/230.
        x = transf(M,move(j,a))
        uv = corr(x)+ofs
        eye,R = views(M,j,a)
        cams.append(eye)
        for k in range(2 if clear else 4):
            obs[i,k],values[i,k] = find(im,x[k],uv[k],R,clear,sw=20,delta=.0012)
    w = weights(j,np.array(cams),values)
    if clear:
        w[:,2:] = 0.
        lost = np.linalg.norm(obs[:,0]-obs[:,1],axis=1)<8.
        # Replace mistaken duplicate associations using the displacement of
        # neighboring valid detections relative to the coarse pose.
        for k in (0,1):
            uv = np.array([corr(transf(M,move(j,a)))[k]+ofs for M,ofs,a in zip(m,d,q)])
            displ = obs[:,k]-uv
            for i in np.where(lost)[0]:
                u = np.array([np.interp(i,np.where(~lost)[0],dd[~lost]) for dd in displ.T])
                x = transf(m[i],move(j,q[i]))[k]
                loc,score = find(bright(images[i],r)/230.,x,uv[i]+u,views(m[i],j,q[i])[1],True,sw=8,delta=.003)
                obs[i,k] = loc
                w[i,k] = expit((score-.59)*35.)
    else:
        w[:,1] *= .5
    return obs,w

def rod_samples(r,j,m,d,P,images):
    clear = j=='clear'
    g = np.array([-2.,-16.,4.,0.] if clear else [0.,-10.,-4.,0.])
    u = project(m,d,P,g,j)
    vec = u[:,5]-u[:,4]
    normal = np.stack([vec[:,1],-vec[:,0]],1)/np.linalg.norm(vec,axis=1)[:,None]
    h = np.r_[24:66:3,159:205:3] if clear else np.r_[22:97:3]
    centerline = u[:,4,None]+((h-18.)/(192. if clear else 82.))[None,:,None]*vec[:,None]
    a = np.arange(-17.,17.1,.5)
    xy = centerline[:,:,None]+normal[:,None,None]*a[:,None]
    s = np.array([sample(features(im,r)[2],xy[i]) for i,im in enumerate(images)])
    w = np.clip((s-.16)*1.5,0,1)
    count = w.sum(2)
    offset = (w*a).sum(2)/(count+.0001)
    std = np.sqrt((w*(a-offset[:,:,None])**2).sum(2)/(count+.0001))
    weight = expit((count-6.)/1.5)*expit((5.3-std)/.45)*expit((10.-abs(offset))/.7)*expit((s.max(2)-.55)/.12)
    if r in ('R05','R07'):
        weight *= .22
    return centerline+normal[:,None]*offset[...,None],weight

def prepare(r):
    rough = initial(r)
    xy,quality = center(r,rough)
    score = scores(r,rough)
    images = list(video(r))
    m = poses(r,time_offset_ms)
    d = np.median(xy-corr(transf(m,c)),axis=1)
    data = {}
    for j in ('clear','black'):
        q = decode(j,score[j])[0]
        obs,w = detect(r,j,m,d,q,images)
        P,_ = solve(r,j,m,d,obs,w,q,(8.,4.,6.),depth=15.)
        points,weight = rod_samples(r,j,m,d,P,images)
        data[j] = (m,d,q,P,obs,w,points,weight)
    return data

def fit_all(data,j):
    global fraction
    args = [np.concatenate(x) for x in zip(*(row[j] for row in data.values()))]
    m,d,q,seed,obs,w,points,weight = args
    clear = j=='clear'
    g0 = (-2.,-16.,4.,0.) if clear else (0.,-10.,-4.,0.)
    strength = .11 if clear else .07
    prior = (10.,5.,6.) if clear else (10.,4.,5.)
    P,g,err,W = optimizer(args,prior,strength,g0,j)
    # Smaller tilt allowance and a reduced camera field correction give
    # alternatives in views with weak constraints on the hinge and tilt.
    regular,_,_,_ = optimizer(args,(8.,2.4,3.),strength*.6,g0,j)
    rigid,_ = solve(None,j,m,d,obs,w,q,(9.,.02,.02),depth=15.)
    fraction = .1
    mid = transf(m,c)
    alt_args = args.copy()
    alt_args[1] = d+(warp(mid)-corr(mid)).mean(1)
    alternative,_,_,_ = optimizer(alt_args,prior,strength,g0,j)
    fraction = 1.
    blend = .53*P[:,0]+.20*regular[:,0]+.17*alternative[:,0]+.10*rigid[:,0]
    print(j,'line parameters',g.round(3),'weighted image RMS (px)',round(np.sqrt((err**2*W).sum()/W.sum()),3))
    start = 0
    series = {}
    for r,take in D.items():
        n = len(take['rgb_ms'])
        sl = slice(start,start+n)
        a = blend[sl].copy()
        # Isolated reversals during occlusion, inconsistent with the rod track.
        med = median_filter(a,size=5,mode='nearest')
        bad = (np.abs(a-med)>4.) & (np.abs(a-q[sl])>4.)
        a[bad] = med[bad]
        # Shift the image-derived angles back to log time. The small exposure
        # offset was estimated by tracking the plate against its interpolated pose.
        t = np.array(take['rgb_ms'])
        a = np.interp(t,t+time_offset_ms,a)
        a = gaussian_filter1d(a,.52)
        a = np.clip(a,-150.,150.)
        idx = np.array(take['query_frames'])[:,None]+np.arange(-2,3)
        series[r] = a[idx].mean(1)
        mr = np.sqrt(np.sum((err[sl,:8]**2)*W[sl,:8],axis=1)/np.maximum(1.e-6,W[sl,:8].sum(1)))
        disp = np.abs(P[sl,0]-alternative[sl,0])
        print(r,'count',len(idx),'weighted marker RMS p50/p95 (px)',np.percentile(mr[idx],[50,95]).round(2),
              'camera sensitivity p95 (degrees)',round(np.percentile(disp[idx],95),2),'isolated reversals',np.where(bad)[0].tolist())
        with open('diagnostics_'+r+'_'+j+'.csv','w',newline='') as f:
            writer = csv.writer(f)
            writer.writerow(['frame','rgb_ms','coarse_deg','physical_deg','alt_camera_deg','tilt_x_deg','tilt_y_deg','marker_rms_px','corrected_deg'])
            for i in range(n):
                writer.writerow([i,t[i],q[start+i],*np.round([P[start+i,0],alternative[start+i,0],P[start+i,1],P[start+i,2],mr[i],a[i]],5)])
        start += n
    return series

def main():
    data = {}
    for r in D:
        print('Tracking',r,flush=True)
        data[r] = prepare(r)
    series = [fit_all(data,j) for j in ('clear','black')]
    result = {}
    for r in D:
        v = np.stack([s[r] for s in series],1)
        assert v.shape == (len(D[r]['query_frames']),2)
        assert np.all(np.isfinite(v)) and np.all(np.abs(v)<=150.)
        result[r] = np.round(v,6).tolist()
    assert list(result)==['R%02d'%i for i in range(1,8)] and sum(map(len,result.values()))==218
    if '--diagnostics-only' not in sys.argv:
        with open('answer.json','w',encoding='utf-8') as f:
            f.write('{'+',\n'.join(json.dumps(k)+':['+','.join('[%.6f,%.6f]'%(x,y) for x,y in pairs)+']' for k,pairs in result.items())+'}\n')
        assert json.load(open('answer.json'))==result

if __name__=='__main__':
    main()
