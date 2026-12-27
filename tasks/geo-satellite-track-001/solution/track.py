"""Blind regional registration, photometry and seeded tracklet association."""

import sys
import json
import math
import itertools
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

cv2.setNumThreads(1)


def project(m, p):
    q = np.asarray(p) @ m[:, :2].T + m[:, 2]
    return q[..., :2] / q[..., 2:]


def features(image):
    k, d = cv2.SIFT_create(contrastThreshold=0.012).detectAndCompute(image, None)
    return np.float32([p.pt for p in k]), d


def catalog(path):
    image = cv2.imread(str(path), 0)
    pts, d = features(image)
    return image, pts, d


def index(descriptors):
    matcher = cv2.FlannBasedMatcher(dict(algorithm=1, trees=3), dict(checks=40))
    matcher.add(descriptors)
    matcher.train()
    return matcher


def match(d, matcher):
    return [a for a, b in matcher.knnMatch(d, k=2) if a.distance < 0.78 * b.distance]


def identify(maps, image):
    names = list(maps)
    matcher = index([maps[n][2] for n in names])
    votes = []
    for flip in [False, True]:
        k, d = features(cv2.flip(image, 1) if flip else image)
        pairs = match(d, matcher)
        for i, name in enumerate(names):
            votes.append((sum(a.imgIdx == i for a in pairs), name, flip))
    _, name, flip = max(votes)
    return name, flip


def basis(x, y):
    return np.stack(
        (
            np.ones_like(x),
            x,
            y,
            x * x,
            x * y,
            y * y,
            x**3,
            x * x * y,
            x * y * y,
            y**3,
            x**4,
            x**3 * y,
            x * x * y * y,
            x * y**3,
            y**4,
        ),
        -1,
    )


def calibrate(ref, frame, pose, accurate):
    # Jointly fit low-frequency gain and offset. The robust image-gradient
    # update acts in normalized sensor coordinates so all eight terms are stable.
    h, w = frame.shape
    y, x = np.nonzero(cv2.erode(frame, np.ones((5, 5), np.uint8)) > 0)
    step = max(1, len(x) // 5000)
    x = x[::step]
    y = y[::step]
    ix = (x - w / 2) / 128
    iy = (y - h / 2) / 128
    B = basis(ix, iy)
    f = frame[y, x].astype(float)
    N = np.array([[128, 0, w / 2], [0, 128, h / 2], [0, 0, 1.0]])
    for it in range(5 if accurate else 3):
        view = cv2.warpPerspective(ref, pose, (w, h), flags=cv2.INTER_CUBIC)
        r = view[y, x].astype(float)
        A = np.c_[B * r[:, None], B * 100]
        weights = (r > 2).astype(float)
        for _ in range(2):
            WA = A.T * weights
            coef = np.linalg.solve(WA @ A + np.eye(A.shape[1]) * 10, WA @ f)
            err = f - A @ coef
            weights = (r > 2) / (1 + (err / 8) ** 2)
        if it == (4 if accurate else 2):
            break
        g = B @ coef[: B.shape[1]]
        gx = cv2.Sobel(view, cv2.CV_32F, 1, 0, scale=0.125)[y, x] * g
        gy = cv2.Sobel(view, cv2.CV_32F, 0, 1, scale=0.125)[y, x] * g
        div = -(gx * ix + gy * iy)
        J = np.column_stack([gx * ix, gx * iy, gx, gy * ix, gy * iy, gy, div * ix, div * iy])
        W = J.T * weights
        correction = np.eye(3) + np.r_[np.linalg.solve(W @ J + np.eye(8), W @ err) / 128, 0].reshape(
            3, 3
        )
        pose = N @ np.linalg.inv(correction) @ np.linalg.inv(N) @ pose
    return pose, coef


def residual(ref, frame, pose, coef, origin, shape):
    h, w = frame.shape
    y, x = np.mgrid[0:h:8, 0:w:8]
    b = basis((x + 3.5 - w / 2) / 128, (y + 3.5 - h / 2) / 128)
    gain = np.clip(cv2.resize(b @ coef[:15], (w, h)), 0.35, 2.0)
    veil = cv2.resize(b @ coef[15:], (w, h)) * 100
    clean = ((frame - veil) / gain).astype(np.float32)
    clean[frame == 0] = 0
    u, v = origin
    M = pose @ np.array([[1, 0, u], [0, 1, v], [0, 0, 1]])
    ground = cv2.warpPerspective(clean, M, shape, flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    mask = cv2.warpPerspective(
        (frame > 0).astype("uint8"), M, shape, flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP
    )
    diff = ground - ref[v : v + shape[1], u : u + shape[0]]
    diff[cv2.erode(mask, np.ones((7, 7), np.uint8)) == 0] = 0
    return diff


Y, X = np.mgrid[-6:7, -6:7]


def detect(diff, origin):
    smooth = cv2.GaussianBlur(diff, (0, 0), 1.05)
    y, x = np.where((smooth > 5.6) & (smooth == cv2.dilate(smooth, np.ones((7, 7), np.uint8))))
    ok = (x >= 6) & (y >= 6) & (x < diff.shape[1] - 6) & (y < diff.shape[0] - 6)
    x = x[ok]
    y = y[ok]
    patch = diff[y[:, None, None] + Y, x[:, None, None] + X]
    u = v = 0
    for _ in range(3):
        inside = (X - u) ** 2 + (Y - v) ** 2 < 4.5**2
        peak = (inside * patch).max((1, 2), keepdims=True)
        weight = inside * np.maximum(patch - 0.4 * peak, 0)
        total = weight.sum((1, 2), keepdims=True) + 1e-9
        u = (weight * X).sum((1, 2), keepdims=True) / total
        v = (weight * Y).sum((1, 2), keepdims=True) / total
    return np.column_stack([x + u.ravel() + origin[0], y + v.ravel() + origin[1], smooth[y, x]])


def register(assets, name, case, maps):
    cv2.setRNGSeed(12)
    cap = cv2.VideoCapture(str(assets / (name + ".mp4")))
    epochs = [0] + case["query_frames"]
    frames = {}
    for t in range(101):
        ok, f = cap.read()
        if not ok:
            raise ValueError(f"Cannot decode {name} frame {t}")
        if min(abs(t - e) for e in epochs) <= 9:
            frames[t] = f[:, :, 0]
    cap.release()
    region, flip = identify(maps, frames[0])
    ref, pts, des = maps[region]
    matcher = index([des])
    poses = {}
    spots = {}
    for t, frame in frames.items():
        if np.mean(frame > 0) < 0.14:
            continue
        k, d = features(cv2.flip(frame, 1) if flip else frame)
        if flip:
            k[:, 0] = frame.shape[1] - 1 - k[:, 0]
        pairs = match(d, matcher)
        if len(pairs) < 12:
            continue
        x = pts[[p.trainIdx for p in pairs]]
        y = k[[p.queryIdx for p in pairs]]
        P, mask = cv2.findHomography(x, y, cv2.RANSAC, 2)
        if P is None or mask.sum() < 12:
            continue
        pose, coef = calibrate(ref, frame, P, t in epochs)
        poses[t] = pose
        if t == 0:
            seeds = project(np.linalg.inv(pose), list(case["seeds"].values()))
            origin = np.maximum(0, np.floor(seeds.min(0) - 255).astype(int))
            size = tuple(np.minimum(ref.shape[::-1], np.ceil(seeds.max(0) + 255).astype(int)) - origin)
        diff = residual(ref, frame, pose, coef, origin, size)
        spots[t] = detect(diff, origin)
    return region, flip, poses, spots


def segment(t, pt, spots):
    obs = {t: pt}
    for sign in (-1, 1):
        last = t
        velocity = np.zeros(2)
        for dt in range(1, 10):
            i = t + sign * dt
            if i not in spots or not len(spots[i]):
                continue
            z = spots[i]
            p = obs[last][:2] + velocity * (i - last)
            cost = ((z[:, :2] - p) ** 2).sum(1) + (2.8 * np.log(z[:, 2] / pt[2])) ** 2
            j = cost.argmin()
            if cost[j] > (4.1 if last == t else 3.2) ** 2:
                continue
            obs[i] = z[j]
            velocity = (z[j, :2] - pt[:2]) / (i - t)
            last = i
    ts = np.array(list(obs)) - t
    values = np.array(list(obs.values()))
    lum = np.median(values[:, 2])
    vel, center = np.linalg.lstsq(np.c_[ts, np.ones(len(ts))], values[:, :2], rcond=None)[0]
    return pt[:2], vel, lum, len(ts), center


def associate(epochs, seeds, spots):
    paths = []
    for seed in seeds:
        pt = min(spots[0], key=lambda q: np.linalg.norm(q[:2] - seed))
        paths.append([segment(0, pt, spots)])
    # Endpoint velocities approximate the integral of a changing velocity over
    # each gap. Assign all incoming tracks jointly to distinct outgoing peaks.
    for prev, t in zip(epochs, epochs[1:]):
        dt = t - prev
        cand = [
            segment(t, z, spots)
            for z in spots[t]
            if np.linalg.norm(seeds - z[:2], axis=1).min() < 3 * t + 5
        ]

        def cost(path, c):
            p, u, lum, n, a = path[-1]
            q, v, b, m, r = c
            # Fall back to the supported endpoint if the other velocity
            # estimate has fewer than four time samples.
            if m < 4:
                v = u
            elif n < 4:
                u = v
            error = np.linalg.norm(r - a - dt * (u + v) * 0.5)
            dv = np.linalg.norm(v - u)
            # A very short or fragmented tracklet can have a plausible but
            # spurious velocity. Check it against the preceding ground chord.
            prior = 0.0
            if len(path) > 1:
                prev_dt = prev - epochs[len(path) - 2]
                prior = np.linalg.norm(q - p - dt * (p - path[-2][0]) / prev_dt)
            return (
                (error / (0.85 + 0.085 * dt)) ** 2
                + (dv / (0.3 + 0.009 * dt)) ** 2
                + (np.log(lum / b) / 0.45) ** 2
                + (prior / (2 + 0.24 * dt)) ** 2
                + max(0, 7 - m) * 1.25
            )

        rows, cols = linear_sum_assignment([[cost(path, c) for c in cand] for path in paths])
        for i, j in zip(rows, cols):
            paths[i].append(cand[j])
    return np.array([[seed] + [a[0] for a in path[1:]] for seed, path in zip(seeds, paths)])


def solve(case, maps, region, flip, poses, spots):
    labels = list(case["seeds"])
    epochs = [0] + case["query_frames"]
    seeds = project(np.linalg.inv(poses[0]), list(case["seeds"].values()))
    ground = associate(epochs, seeds, spots)
    tracks = {}
    gsd = maps[region]["gsd_m_per_px"]
    for label, coords in zip(labels, ground):
        xy = [project(poses[t], p).tolist() for t, p in zip(epochs[1:], coords[1:])]
        path = np.linalg.norm(np.diff(coords, axis=0), axis=1).sum() * gsd
        net = np.linalg.norm(coords[-1] - coords[0]) * gsd
        d = coords[-1] - coords[1]
        tracks[label] = dict(
            xy=xy, path_m=path, net_m=net, heading_deg=math.degrees(math.atan2(d[0], -d[1])) % 360
        )
    _, closest = min(
        (np.linalg.norm(ground[i, 1:] - ground[j, 1:], axis=1).min(), sorted([labels[i], labels[j]]))
        for i, j in itertools.combinations(range(len(labels)), 2)
    )
    return dict(region_id=region, mirrored=flip, closest=closest, tracks=tracks)


def main(root):
    assets = root / "assets"
    data = json.loads((assets / "survey.json").read_text())
    regions = data["regions"]
    clips = data["clips"]
    maps = {r: catalog(assets / (r + ".png")) for r in regions}

    def run(name):
        case = clips[name]
        return solve(case, regions, *register(assets, name, case, maps))

    with ThreadPoolExecutor(4) as pool:
        answers = dict(zip(clips, pool.map(run, clips)))
    speeds = {r: {} for r in regions}
    for name, ans in answers.items():
        for label, row in ans["tracks"].items():
            speeds[ans["region_id"]][label] = row["path_m"] / (100 * clips[name]["seconds_per_frame"])
    ranking = {r: sorted(s, key=s.get, reverse=True) for r, s in speeds.items()}
    (root / "answer.json").write_text(
        json.dumps(dict(clips=answers, fastest_first_by_region=ranking)) + "\n"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
