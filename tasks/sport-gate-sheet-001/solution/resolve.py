"""Recover both sheet axes from visual odometry, parallax and rapid camera motion."""
import argparse
import itertools
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.linalg import solveh_banded
from scipy.signal import butter, find_peaks, sosfiltfilt
from scipy.special import logsumexp
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares, linear_sum_assignment, minimize
from scipy.spatial.transform import Rotation


def track(course):
    centers = np.array([g["center"] for g in course["gates"]])
    normal = np.array([g["forward"] for g in course["gates"]])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    right = np.cross(normal, [0, 0, 1])
    right /= np.linalg.norm(right, axis=1, keepdims=True)
    axes = np.stack([normal, right, np.cross(right, normal)], axis=1)

    cam = course["camera"]
    return centers, axes, camera_mount(cam).T @ cam["body_to_camera_in_body_m"]


def camera_mount(cam):
    tilt = np.deg2rad(cam["tilt_up_deg"])
    s, c = np.sin(tilt), np.cos(tilt)
    # Columns are camera right, down and optical axis in the body frame.
    mount = np.array([[0, s, c], [-1, 0, 0], [0, -c, s]])
    mount = Rotation.from_rotvec(cam["mount_correction_rotvec_rad"]).as_matrix() @ mount
    return mount


def seed(x, rot, centers):
    # Sign the long axis from the first approach. Approximate vertical by
    # averaging camera-up over turns in both directions.
    x = x - x.mean(0)
    forward = np.linalg.svd(x, full_matrices=False)[2][0]
    if x[:max(3, len(x) // 40)].mean(0) @ forward > 0:
        forward = -forward
    left = np.cross(-rot[:, :, 1].mean(0), forward)
    left /= np.linalg.norm(left)
    axes = np.stack([forward, left, np.cross(forward, left)])
    loc = x @ axes.T
    low, high = np.percentile(loc, [.5, 99.5], axis=0)
    # A turn extends a little past each pair of gates.
    scale = (np.ptp(centers[:, 0]) + 2.4) / (high[0] - low[0])
    shift = (centers.min(0) + centers.max(0) - (low + high) * scale) / 2
    return loc * scale, axes, shift


def passes(axis):
    peaks, _ = find_peaks(gaussian_filter1d(axis, 2), height=3,
                          distance=len(axis) // 14, prominence=10)
    if len(peaks) != 8:
        raise ValueError("The reconstruction must cover all eight excursions")
    # Gate 2 precedes the far turn. Gate 3 is on the return. Gates 4
    # and 5 straddle the near turn. Gates 6 and 7 finish each tour.
    start = np.argmin(axis[:peaks[0]])
    windows = []
    for far, end in zip(peaks, [*peaks[1:], len(axis)]):
        near = far + np.argmin(axis[far:end])
        windows.append([(start, far)] * 2 + [(far, near)] * 2
                       + [(near, min(end, len(axis) - 1))] * 3)
        start = near
    return windows


def initial_map(x, rot, course):
    centers, _, arm = track(course)
    pos, basis, shift = seed(x, rot, centers)
    windows = passes((pos + shift)[:, 0])
    lever = (rot @ arm) @ basis.T

    def nearest(y):
        return np.array([
            [lo + np.argmin(np.linalg.norm(y[lo:hi+1] - c, axis=1))
             for (lo, hi), c in zip(lap, centers)] for lap in windows
        ])

    def trajectory(t):
        # Scale the map, not the known camera displacement.
        return (pos * t[0] - lever) @ Rotation.from_rotvec(t[1:4]).as_matrix().T + t[4:]

    # Estimate a single similarity from the course and nearby path chords.
    # No crossing-sheet data enter the fit.
    prior = np.r_[1., np.zeros(3), shift]
    params = prior.copy()
    for span in (4, 3, 2, 1, 1):
        idx = nearest(trajectory(params))
        lo = np.maximum(idx - span, 0)
        hi = np.minimum(idx + span, len(pos) - 1)

        def residual(t):
            y = trajectory(t)
            u = y[idx] - centers
            v = y[hi] - y[lo]
            along = (u * v).sum(2, keepdims=True) / np.maximum(
                (v * v).sum(2, keepdims=True), 1e-9
            )
            return np.r_[(u - v * along).ravel(),
                         (t - prior) * [1.5, 1, 1, 1, .1, .1, .1]]

        params = least_squares(residual, params, loss="soft_l1", f_scale=.23).x
    turn = Rotation.from_rotvec(params[1:4]).as_matrix()
    return pos @ turn.T * params[0] + params[4:], turn @ basis @ rot


def fisheye(vec, cal):
    fx, fy, cx, cy, k1, k2, k3, k4 = cal
    x, y, z = np.moveaxis(vec, -1, 0)
    radius = np.hypot(x, y) + 1e-15
    theta = np.arctan2(radius, z)
    q = theta**2
    d = theta * (1 + q*(k1 + q*(k2 + q*(k3 + q*k4)))) / radius
    return np.stack((cx + fx*x*d, cy + fy*y*d), axis=-1)


def rolling_projector(f, p, rot, cal, readout):
    velocity = CubicSpline(f, p)(f, 1)
    derivative = CubicSpline(f, rot)(f, 1)

    def project(k, points):
        v = points - p[k]
        ray = np.einsum("...i,...ij->...j", v, rot[k])
        dv = (np.einsum("...i,...ij->...j", v, derivative[k])
              - np.einsum("...i,...ij->...j", velocity[k], rot[k]))
        uv = fisheye(ray, cal)
        for _ in range(2):
            dt = (uv[..., 1, None] / 480 - .5) * readout
            uv = fisheye(ray + dt*dv, cal)
        return uv

    return project


def sample(gray, k, uv):
    # Bilinear sampling. COLMAP places the first pixel centre at (.5, .5).
    x, y = (uv - .5).transpose(2, 0, 1)
    x = np.clip(x, 0, gray.shape[2] - 1.0001)
    y = np.clip(y, 0, gray.shape[1] - 1.0001)
    i, j = x.astype(int), y.astype(int)
    a, b = x - i, y - j
    u = gray[k[:, None], j, i]*(1 - a) + gray[k[:, None], j, i + 1]*a
    v = gray[k[:, None], j + 1, i]*(1 - a) + gray[k[:, None], j + 1, i + 1]*a
    return u*(1 - b) + v*b


def edge_fit(f, p, rot, rims, cal, readout, gray, sigma):
    """Fit one similarity to the inside edges of the dark gate bands."""
    end = np.roll(rims, -1, axis=1)
    inside = rims.mean(1)[:, None] - (rims + end)/2
    inside /= np.linalg.norm(inside, axis=2, keepdims=True)
    # Avoid the printed corner patterns and mostly edge-on views.
    t = np.linspace(.14, .86, 6)
    points = rims[:, :, None, :]*(1 - t[:, None]) + end[:, :, None, :]*t[:, None]
    inward = np.broadcast_to(inside[:, :, None, :], points.shape).reshape(-1, 3)
    points = points.reshape(-1, 3)
    v = points - p[:, None]
    ray = np.einsum("fki,fij->fkj", v, rot)
    dist = np.linalg.norm(v, axis=-1)
    k, j = np.where((dist > 1.35) & (dist < 8.5) & (ray[:, :, 2] > dist*.35)
                    & (np.abs(v[:, :, 0]) > dist*.52))
    project = rolling_projector(f, p, rot, cal, readout)
    uv = project(k, points[j])
    good = ((uv[:, 0] > 15) & (uv[:, 0] < 625) & (uv[:, 1] > 15) & (uv[:, 1] < 465))
    k, j, uv = k[good], j[good], uv[good]
    q = points[j]
    tangent = (end - rims).repeat(len(t), axis=1).reshape(-1, 3)
    edge = project(k, q + .01*tangent[j]) - uv
    normal = np.stack([-edge[:, 1], edge[:, 0]], axis=1)
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    scale = np.sum((project(k, q + .01*inward[j]) - uv)*normal, axis=1) / .01
    normal *= np.sign(scale)[:, None]
    scale = abs(scale)
    radius = min(.65, 3*sigma + .18)
    dx = np.linspace(-radius, radius, 97)
    profiles = sample(gray, k, uv[:, None, :] + (normal*scale[:, None])[:, None, :]*dx[None, :, None])

    # Linearize the displacement of each edge in metres along its image normal.
    shifted = project(k[:, None], q[:, None] + np.eye(3)[None]*.002)
    diff = np.sum((shifted - uv[:, None, :])*(normal/scale[:, None])[:, None, :], axis=2)/.002
    jac = np.column_stack([-np.sum(q*diff, axis=1), np.cross(diff, q), -diff])
    step = dx[1] - dx[0]
    strength = gaussian_filter1d(profiles, sigma/step, order=1, axis=1, mode="nearest")*sigma/step
    strength = np.clip(strength, -22, 35)
    factor = np.array([.1, .08, .08, .08, .4, .4, .4])
    design = jac*factor
    rows = np.arange(len(q))

    def loss(z):
        # Interpolate the signed gradient along each normal with a cubic.
        ix = (design @ z - dx[0])/step
        active = (ix > 1) & (ix < len(dx) - 2)
        u = np.clip(ix, 1, len(dx) - 2.001)
        i = u.astype(int)
        a, b, c, d = (strength[rows, i+l] for l in [-1, 0, 1, 2])
        s = u - i
        h = .5*(c - a)
        m = a - 2.5*b + 2*c - .5*d
        n = (d - a)*.5 + 1.5*(b - c)
        score = b + s*(h + s*(m + s*n))
        grad = (h + s*(2*m + s*3*n))*active/step
        return -score.mean() + .15*z@z, -(design.T@grad)/len(q) + .3*z

    fit = minimize(loss, np.zeros(7), method="BFGS", jac=True, options={"maxiter": 40, "gtol": 1e-5})
    z = fit.x*factor
    turn = Rotation.from_rotvec(z[1:4]).as_matrix()
    return p @ turn.T * np.exp(z[0]) + z[4:], turn @ rot


def keyframes(video, ids):
    stream = cv2.VideoCapture(str(video))
    try:
        images = np.empty((len(ids), 480, 640), dtype=np.uint8)
        i = 0
        for k in range(int(ids[-1]) + 1):
            if not stream.grab():
                raise ValueError("Truncated video")
            if k == ids[i]:
                ok, frame = stream.retrieve()
                if not ok:
                    raise ValueError("Cannot decode frame")
                images[i] = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                i += 1
        if i != len(ids):
            raise ValueError("Incomplete keyframes")
        return images
    finally:
        stream.release()


def passages(t, y, centers, axes):
    passed = []
    for g, (c, basis) in enumerate(zip(centers, axes)):
        local = (y - c) @ basis.T
        d = local[:, 0]
        ix = np.flatnonzero((d[:-1] < 0) & (d[1:] >= 0))
        for i in ix:
            w = -d[i]/(d[i+1] - d[i])
            if np.max(abs((1-w)*local[i, 1:] + w*local[i+1, 1:])) < .8:
                passed.append((t[i] + w*(t[i+1] - t[i]), g))
    times, gates = zip(*sorted(passed))
    if list(gates) != list(range(7))*8 + [0]:
        raise ValueError("Failed to register all 57 passages")
    return np.array(times[:-1])


def register(workspace, poses):
    course = json.loads((workspace / "course.json").read_bytes())
    with poses.open(encoding="ascii") as file:
        cal = np.array(file.readline().strip().split(",")[1:], dtype=float)
    samples = np.loadtxt(poses, delimiter=",", skiprows=2)
    f = samples[:, 0].astype(int)
    if len(f) < 2 or not np.all(np.diff(f) > 0):
        raise ValueError("Expected poses in increasing frame order")
    gray = keyframes(workspace / "race.mp4", f)
    rot = Rotation.from_quat(samples[:, 4:8]).as_matrix()
    p, rot = initial_map(samples[:, 1:4], rot, course)
    rims = np.array([gate["rim"] for gate in course["gates"]])
    cam = course["camera"]
    for width in (.19, .125, .075):
        p, rot = edge_fit(f, p, rot, rims, cal, cam["readout_frames"], gray, width)
    centers, axes, arm = track(course)
    t = np.arange(f[0], f[-1], .2)
    body = CubicSpline(f, p - rot @ arm)(t)
    events = passages(t, body, centers, axes)
    return events, f, p, rot, cal, cam


def track_pairs(video):
    """Keep feature identities across adjacent frames for depth estimation."""
    cap = cv2.VideoCapture(str(video))
    p = np.empty((0, 2), np.float32)
    vel = np.empty_like(p)
    ids = np.empty(0, np.int32)
    count, pairs = 0, []
    params = dict(winSize=(17, 17), maxLevel=2, flags=cv2.OPTFLOW_USE_INITIAL_FLOW,
                  criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 14, .015))
    try:
        for fr in itertools.count():
            ok, image = cap.read()
            if not ok:
                break
            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            if fr and len(p):
                q, status, err = cv2.calcOpticalFlowPyrLK(prev, gray, p, p + vel, **params)
                keep = np.flatnonzero(status.ravel() & (err.ravel() < 27)
                                      & (q[:, 0] >= 10) & (q[:, 0] <= 630)
                                      & (q[:, 1] >= 10) & (q[:, 1] <= 470))
                u, v, ids = p[keep], q[keep], ids[keep]
                obs = np.column_stack((np.full(len(u), fr-1), ids, u, v, err[keep, 0]))
                pairs.append(obs.astype(np.float32))
                p, vel = v, np.clip(v-u, -75, 75)
            if len(p) < .79*360 or fr % 12 == 0:
                mask = np.zeros_like(gray)
                mask[12:-12, 12:-12] = 255
                for x, y in np.rint(p).astype(int):
                    cv2.circle(mask, (int(x), int(y)), 10, 0, -1)
                new = cv2.goodFeaturesToTrack(gray, max(1, 360-len(p)), .005, 11,
                                             mask=mask, blockSize=5)
                if new is not None:
                    new = new.reshape(-1, 2)
                    ids = np.r_[ids, np.arange(count, count+len(new), dtype=np.int32)]
                    count += len(new)
                    if len(p):
                        nn = np.argmin(np.sum((p[None]-new[:, None])**2, axis=2), axis=1)
                        vel = np.r_[vel, vel[nn]]
                    else:
                        vel = np.zeros_like(new)
                    p = np.r_[p, new]
            prev = gray
        return np.concatenate(pairs)
    finally:
        cap.release()


def rays(uv, cal):
    fx, fy, cx, cy, k1, k2, k3, k4 = cal
    xy = (uv - np.array([cx-.5, cy-.5])) / [fx, fy]
    r = np.linalg.norm(xy, axis=1) + 1e-12
    theta = r.copy()
    for _ in range(5):
        a = theta**2
        theta -= (theta*(1+a*(k1+a*(k2+a*(k3+a*k4)))) - r) / (
            1+a*(3*k1+a*(5*k2+a*(7*k3+a*9*k4))))
    return np.column_stack([xy*(np.sin(theta)/r)[:, None], np.cos(theta)])


def apply(rot, v):
    return np.einsum("nij,nj->ni", rot, v)


def dot(a, b):
    return np.einsum("ni,ni->n", a, b)


def unit(v):
    return v / np.maximum(1e-10, np.sqrt(dot(v, v)))[:, None]


def triangulate(ray, eye, ids):
    # A point X on a viewing ray a satisfies (I-aa^T)(X-eye) = 0.
    # Fit one X over the track. Reweight by angular reprojection error.
    projection = eye - dot(eye, ray)[:, None]*ray
    w = np.ones(len(ray))
    for threshold in (.02, .009):
        h = np.eye(3)*np.bincount(ids, w)[:, None, None]
        for i in range(3):
            for j in range(i, 3):
                h[:, i, j] -= np.bincount(ids, w*ray[:, i]*ray[:, j])
                h[:, j, i] = h[:, i, j]
        b = np.column_stack([np.bincount(ids, w*z) for z in projection.T])
        points = np.linalg.solve(h + np.eye(3)*1e-5, b[:, :, None])[:, :, 0]
        vec = points[ids] - eye
        inv_depth = 1/np.maximum(dot(vec, ray), .15)
        error = inv_depth[:, None]*vec - ray
        w = 1/(1 + dot(error, error)/threshold**2)
    weight = np.maximum(.05, w)*np.clip(np.bincount(ids)[ids]/8, .25, 1)
    return inv_depth, weight


def rate_observations(tracks, f, pos, rot, cal, cam):
    """Remove parallax in the survey frame and express the residual in body axes."""
    tr = tracks[(tracks[:, 0] >= f[0]) & (tracks[:, 0] < f[-1])]
    fr = tr[:, 0].astype(int)
    fine = np.arange(f[0]-2, f[-1]+2.01, .125)
    p = CubicSpline(f, pos)(fine)
    r = Rotation.from_matrix(CubicSpline(f, rot)(fine)).as_matrix()
    mount = camera_mount(cam)
    shutter = cam["readout_frames"]

    def at(frame, uv):
        dt = shutter*((uv[:, 1]+.5)/480-.5)
        x = 8*(frame+dt-fine[0])
        i = np.floor(x).astype(int)
        a = (x-i)[:, None]
        eye = p[i]+a*(p[i+1]-p[i])
        ray = rays(uv, cal)
        v = apply(r[i], ray)*(1-a)+apply(r[i+1], ray)*a
        return eye, unit(v), dt

    p0, u0, dt0 = at(fr, tr[:, 2:4])
    p1, u1, dt1 = at(fr+1, tr[:, 4:6])
    ray = unit(u0+u1)
    inv, weights = triangulate(ray, (p0+p1)/2, tr[:, 1].astype(int))
    k = fr-f[0]
    to_body = (r[(k+2)*8+4] @ mount.T).transpose(0, 2, 1)
    a = apply(to_body, ray)
    apparent = apply(to_body, np.cross(ray, u0-u1))*120
    parallax = apply(to_body, np.cross(ray, p1-p0))*120*inv[:, None]
    y = apparent-parallax
    w = np.clip(1-tr[:, 6]/30, .1, 1)*weights
    body = r[(np.arange(f[-1]-f[0]+1)+2)*8] @ mount.T
    base = Rotation.from_matrix(body[:-1].transpose(0, 2, 1) @ body[1:]).as_rotvec()*120
    # Each pair integrates angular velocity over portions of up to three intervals.
    mix = np.column_stack([np.maximum(0., -dt0),
                           1+np.minimum(dt1, 0)-np.maximum(dt0, 0),
                           np.maximum(0., dt1)])
    return k, a.astype("f"), y.astype("f"), mix, w.astype("f"), base


def angular_rates(k, ray, target, mix, weights, base):
    """Estimate corrections to the coarse motion by robust banded least squares."""
    n = len(base)
    h = np.eye(3, dtype="f") - ray[:, :, None]*ray[:, None, :]
    w = weights
    # For a unit ray a, projecting an angular velocity with I-aa^T
    # removes its unobservable component along a. This matrix is idempotent.
    for scale in (.4, .16, .08, .04):
        bands = np.zeros((9, 3*(n+2)))
        rhs = np.zeros((n+2, 3))
        for i in range(3):
            z = w*mix[:, i]
            for j in range(3):
                rhs[i:i+n, j] += np.bincount(k, z*target[:, j], minlength=n)
            for t in range(i, 3):
                pair = z*mix[:, t]
                for j in range(3):
                    for l in range(j if t == i else 0, 3):
                        row = 3*(t-i)+l-j
                        bands[row, 3*i+j:3*(i+n)+j:3] += np.bincount(
                            k, pair*h[:, j, l], minlength=n)
        bands[0] += .1
        corr = solveh_banded(bands, rhs.ravel(), lower=True).reshape(-1, 3)
        est = sum(corr[k+i]*mix[:, i:i+1] for i in range(3))
        err = apply(h, est) - target
        w = (weights/(1+dot(err, err)/scale**2)).astype("f")
    return base+corr[1:-1]


OFFSETS = np.arange(-150, 151, 10) / 1000
DELAYS = np.arange(-24, 25, 2) / 1000


def sheet(path):
    raw = np.loadtxt(path, delimiter=",", skiprows=1, dtype=int)
    records = np.full((8, 7, len(OFFSETS)), np.nan)
    for row, col, *values in raw:
        records[row-1, col-1] = values
    if not np.isfinite(records).all():
        raise ValueError("Incomplete gyro sheet")
    return records.reshape(56, -1)/1000


def traces(rate, events, first):
    sos = butter(4, [20, 40], btype="bandpass", fs=120, output="sos")
    v = sosfiltfilt(sos, rate[:, 2])
    times = events[None, :, None]+120*(DELAYS[:, None, None]+OFFSETS)
    return np.interp(times, np.arange(len(v))+first+.5, v)


def infer(workspace, poses):
    cv2.setNumThreads(1)
    events, f, p, rot, cal, cam = register(workspace, poses)
    cv2.setNumThreads(2)
    pairs = track_pairs(workspace / "race.mp4")
    rate = angular_rates(*rate_observations(pairs, f, p, rot, cal, cam))
    return traces(rate, events, f[0])


def correlations(visual, records):
    def normalized(x):
        return x/np.maximum(np.linalg.norm(x, axis=-1, keepdims=True), 1e-12)
    return normalized(visual) @ normalized(records).T


def evidence(visual, records):
    # The eight visits to one gate share a registration error. Allow
    # additional jitter on each visit, conditional on that common delay.
    corr = correlations(visual, records)
    kernel = np.exp(-.5*((DELAYS[:, None]-DELAYS[None, :])/.004)**2)
    kernel /= kernel.sum(1, keepdims=True)
    weights = kernel @ np.exp(10*corr).reshape(len(DELAYS), -1)
    logw = np.log(weights).T.reshape(8, 7, 8, 7, -1)
    # lap, candidate row, gate, candidate column, common delay
    return logw.transpose(0, 2, 1, 3, 4)


def rank(logw):
    orders = np.array(list(itertools.permutations(range(8))))
    prior = -.5*(DELAYS/.012)**2
    prior -= logsumexp(prior)

    def best(matrix, idx):
        i, j = linear_sum_assignment(matrix, maximize=True)
        return float(matrix[i, j].sum()), idx, j

    # For each possible chronology, combine all eight visits before
    # integrating out the shared delay for each gate-column pairing.
    pool = []
    best_score = -np.inf
    for start in range(0, len(orders), 512):
        batch = orders[start:start+512]
        scores = logw[0, batch[:, 0]].copy()
        for i in range(1, 8):
            scores += logw[i, batch[:, i]]
        matrices = logsumexp(scores+prior, axis=-1)/10
        for k, matrix in enumerate(matrices):
            item = best(matrix, start+k)
            pool.append(item)
            if item[0] > best_score:
                best_score, idx, cols = item
                winning = matrix.copy()

    # The runner-up can have the same chronology and a different column order.
    for gate, col in enumerate(cols):
        other = winning.copy()
        other[gate, col] = -np.inf
        pool.append(best(other, idx))
    pool.sort(key=lambda item: -item[0])
    return [(score, {"rows": (orders[j]+1).tolist(), "columns": (c+1).tolist()})
            for score, j, c in pool[:2]]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("workspace", type=Path)
    ap.add_argument("poses", type=Path)
    args = ap.parse_args()
    visual = infer(args.workspace, args.poses)
    records = sheet(args.workspace / "sheet.csv")
    (score, answer), (second, _) = rank(evidence(visual, records))
    if score <= second + 1e-10:
        raise ValueError("Ambiguous order")
    print(f"Joint score {score:.6f}, runner-up {second:.6f}")
    (args.workspace / "answer.json").write_text(json.dumps(answer) + "\n", encoding="utf-8")
