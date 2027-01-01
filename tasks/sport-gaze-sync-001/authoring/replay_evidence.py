"""Media-only search for the observed service. Run from any directory.

Usage: python replay_evidence.py /path/to/environment/assets
Writes a machine-readable diagnostic to stdout. No GT, score, or playback record is read.
The detector is a witness for these two fixed recordings. It assumes a side-on
table, a compact white ball, and visible pursuit of the ball after the rally.
"""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.ndimage import gaussian_filter1d as gf

cv.setNumThreads(2)

# Inner eye corners in the first frame, in image order.
CORNERS = (304, 151, 539, 146)


def moving_points(reference):
    v = cv.VideoCapture(str(reference))
    N = int(v.get(7))

    # compact subpixel white-ball candidates, in full source coordinates
    def fetch():
        ok, img = v.read()
        if not ok:
            return None
        rgb = cv.resize(img[45:378, 120:840], (480, 222), interpolation=cv.INTER_AREA)
        b, g, r = cv.split(rgb)
        return cv.min(cv.min(g, r), b)

    u = h = fetch()
    pts = []
    table = []
    kernel = np.ones((9, 9), np.uint8)
    for j in range(N):
        pts.append(v.get(cv.CAP_PROP_POS_MSEC) / 1000.0)
        w = fetch()
        if w is None:
            w = h
        residual = cv.subtract(h, cv.max(u, w))
        spatial = cv.subtract(h, cv.blur(h, (15, 15)))
        white = cv.multiply(cv.subtract(h, 105), 1.5)
        det = cv.GaussianBlur(
            cv.min(residual, cv.min(white, cv.multiply(spatial, 1.5))), (5, 5), 1.15
        )
        y, x = np.where((det == cv.dilate(det, kernel)) & (det >= 20))
        if len(y):
            ix = np.argsort(-det[y, x])[:24]
            y = y[ix]
            x = x[ix]
            table.append(
                np.stack(
                    [np.full(len(x), j), 2 * x + 160, 2 * y + 60, det[y, x], h[y, x]],
                    axis=1,
                )
            )
        u = h
        h = w
    return np.concatenate(table), np.asarray(pts)


def paths(points, ts):
    points = points.astype(float)

    seek = np.searchsorted(points[:, 0], np.arange(len(ts) + 1))
    eligible = (
        (points[:, 0] > 7)
        & (points[:, 0] < len(ts) - 8)
        & (points[:, 3] > 35)
        & (points[:, 4] > 144)
    )

    def find(tr):
        if tr:
            sel = eligible & (points[:, 2] < 302) & (points[:, 3] > 49)
        else:
            sel = (
                eligible
                & (points[:, 2] < 431)
                & (points[:, 2] > 153)
                & (abs(points[:, 1] - 642) < 174)
            )
        fr, x, y = points[sel, :3].T
        after = fr.astype(int) + 2
        other = points[seek[after, None] + np.arange(20)[None, :]]
        vel = (other[:, :, 1] - x[:, None]) * 0.5
        vert = (other[:, :, 2] - y[:, None]) * 0.5
        accept = (other[:, :, 0] == after[:, None]) & (other[:, :, 3] > 27)
        if tr:
            accept &= (abs(vel) < 14) & (abs(vert - 1.8) < 3.3)
        else:
            accept &= (
                (abs(vel) > 14)
                & (abs(vel) < 111)
                & (abs(vert) < 38)
                & (abs(x[:, None] - 642) < abs(vel) * 1.38)
            )
        f, q = np.nonzero(accept)
        tracks = np.stack(
            (fr[f], x[f], y[f], vel[f, q], vert[f, q] - (1.8 if tr else 0)), 1
        )
        conf = []
        for sub in range(0, len(tracks), 3000):
            fi, xx, yy, vx, vy = tracks[sub : sub + 3000].T
            wt = np.zeros(len(fi))
            for step in range(-6, 7) if tr else range(-3, 4):
                key = fi.astype(int) + step
                block = points[seek[key, None] + np.arange(20)[None, :]]
                px = xx + step * vx
                py = yy + step * vy + (0.9 * step * step if tr else 0)
                dx = (block[:, :, 1] - px[:, None]) / (
                    3.1 + 0.41 * abs(step) if tr else 4 + 1.4 * step * step
                )
                dy = (block[:, :, 2] - py[:, None]) / (
                    3.3 + 0.6 * abs(step) if tr else 5 + 1.45 * step * step
                )
                wt += np.max(
                    np.exp(-0.5 * (dx * dx + dy * dy))
                    * (block[:, :, 0] == key[:, None])
                    * np.minimum(1, block[:, :, 3] / 75),
                    axis=1,
                )
            conf.extend(wt.tolist())
        out = []
        used = np.zeros(len(ts) + 128)
        for j in np.argsort(-np.array(conf)):
            if conf[j] < (7.1 if tr else 3.55):
                break
            k, x0, y0, v0, w0 = tracks[j]
            m = k - w0 / 1.8 if tr else k + (642 - x0) / v0
            ix = round(m)
            pad = 25 if tr else 4
            if used[ix]:
                continue
            used[max(0, ix - pad) : ix + pad + 1] = 1
            out.append([m, x0, y0, v0, conf[j]])
        return np.array(sorted(out))

    return find(True), find(False)


def collect(reference):
    v = cv.VideoCapture(str(reference))

    def get():
        ok, a = v.read()
        if not ok:
            return None
        arr = a[295:432, 450:]
        blue, green, red = cv.split(arr)
        return cv.min(blue, cv.min(green, red))

    f = h = get()
    z = []
    for i in range(int(v.get(7))):
        q = get()
        if q is None:
            q = h
        res = cv.subtract(h, cv.max(f, q))
        C = cv.min(
            cv.multiply(cv.subtract(h, 160), 2.0),
            cv.min(cv.multiply(cv.subtract(h, cv.blur(h, (15, 15))), 1.4), res),
        )
        C = cv.GaussianBlur(C, (5, 5), 1)
        y, x = np.where((C == cv.dilate(C, np.ones((9, 9), np.uint8))) & (C >= 14))
        order = np.argsort(-C[y, x])[:14]
        for a, b in zip(x[order], y[order]):
            z.append((i, a + 450, b + 295, C[b, a], h[b, a]))
        f, h = h, q
    return np.array(z)


def trajectories(dots, length=11):
    b = dots.astype(float)
    size = int(b[-1, 0]) + 1
    idx = np.searchsorted(b[:, 0], np.arange(size))
    sel = b[
        (b[:, 2] >= 306)
        & (b[:, 1] >= 482)
        & (b[:, 0] >= 8)
        & (b[:, 0] < size - 12)
        & (b[:, 3] >= 20)
    ]
    time, x, y = sel[:, :3].T
    # Search for the top of a small rightward arc.
    end = time.astype(int) + 3
    more = b[np.minimum(idx[end, None] + np.arange(14)[None, :], len(b) - 1)]
    vx = (more[:, :, 1] - x[:, None]) / 3
    vy = (more[:, :, 2] - y[:, None]) / 3
    f, u = np.nonzero(
        (more[:, :, 0] == end[:, None]) & (vx > 3) & (vx < 26) & (abs(vy - 2) < 2.8)
    )
    xy = np.stack((time[f], x[f], y[f], vx[f, u], vy[f, u] - 2), 1)
    levels = []
    for j in range(0, len(xy), 1500):
        t, a, g, h, v = xy[j : j + 1500].T
        C = np.zeros(t.shape)
        for lag in range(-length // 2 + 1, length // 2 + 1):
            key = t.astype(int) + lag
            near = b[np.minimum(idx[key, None] + np.arange(14)[None, :], len(b) - 1)]
            px = (a + h * lag)[:, None]
            py = (g + v * lag + 0.62 * lag * lag)[:, None]
            dist = ((near[:, :, 1] - px) / 3.4) ** 2 + ((near[:, :, 2] - py) / 3.8) ** 2
            C += (
                (near[:, :, 0] == key[:, None])
                * np.minimum(1, near[:, :, 3] / 32)
                * np.exp(-0.5 * dist)
            ).max(1)
        levels.extend(C.tolist())
    seen = np.zeros(size)
    out = []
    for j in np.argsort(-np.asarray(levels)):
        if levels[j] < 0.47 * length:
            break
        t, a, g, h, v = xy[j]
        if seen[int(t)]:
            continue
        seen[int(t) - 5 : int(t) + 6] = 1
        out.append([t, a, g, h, v, levels[j]])
    return np.asarray(sorted(out))


def verify(reference, hops):
    c = cv.VideoCapture(str(reference))
    rows = []
    for u in hops:
        frame, x, y, vx, vy, _score = u
        c.set(1, int(frame) - 5)
        val = []
        for k in range(-5, 6):
            _ok, img = c.read()
            px = x + k * vx
            py = y + k * vy + 0.62 * k * k
            if not (450 < px < 950 and 285 < py < 422):
                continue
            area = cv.getRectSubPix(img, (33, 33), (px, py))
            core = area[11:22, 11:22].min(axis=2)
            pos = np.unravel_index(core.argmax(), core.shape)
            yy, xx = np.ogrid[:33, :33]
            radius = np.hypot(yy - 11 - pos[0], xx - 11 - pos[1])
            outer = area[(radius >= 5) & (radius <= 13)].astype(float)
            # isolate compact white dot on grey floor, reject shoes and jersey pixels
            bg = outer.mean(1)
            s = area[1:20, 4:29].astype(float)
            neutral = (
                np.percentile(s.max(2) - s.min(2), 90) < 28
                and np.percentile(s.min(2), 10) > 125
            )
            if neutral and core.max() > 186 and core.max() > np.median(bg) + 24:
                val.append(k)
        rows.append([*u, len(val)])
    c.release()
    return np.array(rows)


def changes(reference):
    v = cv.VideoCapture(str(reference))
    p = None
    jumps = []
    while True:
        ok, img = v.read()
        if not ok:
            break
        a = cv.resize(
            cv.cvtColor(img, 6)[112:422], (180, 58), interpolation=cv.INTER_AREA
        )
        if p is None:
            p = a
        jumps.append(cv.absdiff(a, p).mean())
        p = a
    return np.array(jumps)


def extract(d, anchors):
    v = cv.VideoCapture(str(d / "eyes.mp4"))
    f0 = cv.cvtColor(v.read()[1], cv.COLOR_BGR2GRAY)
    v.set(1, 0)
    lx, ly, rx, ry = anchors
    left = f0[ly - 13 : ly + 19, lx - 17 : lx + 25]
    right = f0[ry - 13 : ry + 19, rx - 25 : rx + 17]

    def match(x, y, pat, px, wx, wy):
        u = x - px - wx
        w = y - 13 - wy
        z = cv.matchTemplate(
            img[w : w + pat.shape[0] + 2 * wy, u : u + pat.shape[1] + 2 * wx],
            pat,
            cv.TM_CCOEFF_NORMED,
        )
        _, sc, _, (a, b) = cv.minMaxLoc(z)
        return x - wx + a, y - wy + b, sc

    out = []
    for i in range(int(v.get(7))):
        img = cv.cvtColor(v.read()[1], cv.COLOR_BGR2GRAY)
        rx, ry, rs = match(rx, ry, right, 25, 57, 37)
        lx, ly, ls = match(rx - 245, ry + 12, left, 17, 34, 35)
        R = np.array([[rx - lx, ly - ry, lx], [ry - ly, rx - lx, ly]], float)
        R[:, :2] /= 245.0
        R[:, 2] -= R[:, :2] @ np.array([165, 70])
        strip = cv.warpAffine(
            img, R, (575, 100), flags=cv.INTER_LINEAR | cv.WARP_INVERSE_MAP
        )
        chips = [strip[:, :165][:, ::-1], strip[:, 410:]]
        row = [lx, ly, rx, ry, ls, rs]
        for a in chips:
            edges = cv.GaussianBlur(a, (5, 5), 1).astype(float)
            w = np.clip(100 - edges[42:64, 15:145], 0, None)
            center = np.average(np.arange(15, 145), weights=w.sum(0) + 1e-9)
            i0 = round(center)
            # upper dark band and surrounding eyelid
            prof = np.mean(edges[:65, i0 - 13 : i0 + 13], axis=1)
            yy = np.average(
                np.arange(14, 51), weights=np.maximum(71 - prof[14:51], 0) ** 2 + 0.001
            )
            grad = edges[41:63, 57:140] - edges[41:63, 47:130]
            xx = np.median(grad.argmax(1)) + 52
            row.extend([center, yy, xx, prof[15:51].argmin() + 15, prof[15:51].min()])
        out.append(row)

    return np.array(out)


def search(directory):
    reference = directory / "reference.mp4"
    eyes = extract(directory, CORNERS)
    horizontal = gf((eyes[:, 11] - eyes[:, 6]) / 2, 1.6)
    vertical = gf((eyes[:, 7] + eyes[:, 12]) / 2, 2.0)
    peak = int(np.argmin(vertical))
    mask = horizontal > horizontal.max() - 0.18 * np.ptp(horizontal)
    reach = np.flatnonzero(mask)
    low = int(reach[-1] + 10)
    reset = int(low + np.argmax(vertical[low:peak]))
    points, pts = moving_points(reference)
    tosses, crossings = paths(points, pts)
    cuts = changes(reference)
    hops = trajectories(collect(reference))
    hops = verify(
        reference,
        hops[
            (hops[:, 1] > 590)
            & (hops[:, 2] > 303)
            & (hops[:, 5] > 5.5)
            & (hops[:, 3] > 4)
        ],
    )
    fps = 30000.0 / 1001
    # The direction, event spacings and order come from the eye clip.
    # Ball arcs can precede the maximum rightward eye position. A cut can precede
    # re-acquisition. The grid below changes both time gates and the support cutoff.
    event_lag = (peak - int(reach[0])) / 30
    cut_lag = (peak - reset) / 30 + 0.3

    sweep = int(np.argmax(gf((eyes[:, 11] - eyes[:, 6]) / 2, 1.6, order=1)))
    right = crossings[crossings[:, 3] > 0, 0]
    midline_lag = (peak - sweep) / 30

    def candidates(width, support, omit_floor=False):
        found = []
        for t, x, y, dx, sc in tosses:
            # Right-side arc (includes false positives). Coordinates of the
            # over-table detector are scaled to a 1280-wide analysis grid.
            if x < 640:
                continue
            t_sec = t / fps
            cutids = np.flatnonzero((cuts > 12) & (abs(pts - t_sec + cut_lag) < width))
            earlier = hops[
                (abs(hops[:, 0] / fps - t_sec + event_lag) < width)
                & (hops[:, -1] >= support)
            ]
            passes = right[abs(right / fps - t_sec + midline_lag) < width]
            if len(cutids) and (len(earlier) or omit_floor) and len(passes):
                nearest = min(passes, key=lambda p: abs(p / fps - t_sec + midline_lag))
                # Average offsets from two independent events, then measure apex time.
                start = ((t_sec - peak / 30) + (nearest / fps - sweep / 30)) / 2
                found.append(
                    {
                        "apex_frame": round(float(t)),
                        "edit_frames": cutids.tolist(),
                        "floor_frames": earlier[:, 0].astype(int).tolist(),
                        "rightward_crossing": round(float(nearest), 2),
                        "start_seconds": round(float(start), 5),
                        "last_apex_seconds": round(round(float(t)) / fps, 6),
                    }
                )
        return found

    rows = []
    for width in [0.35, 0.45, 0.55, 0.65]:
        for support in [7, 8, 9]:
            rows.append(
                {
                    "width": width,
                    "support": support,
                    "matches": candidates(width, support),
                }
            )
    # Expose every competing event and abstain if any settings disagree.
    answers = {
        (m["start_seconds"], m["last_apex_seconds"])
        for entry in rows
        for m in entry["matches"]
    }
    pick = None
    if len(answers) == 1 and all(len(entry["matches"]) == 1 for entry in rows):
        a, b = next(iter(answers))
        pick = {"start_seconds": a, "last_apex_seconds": b}
    print(
        json.dumps(
            {
                "eye_frames": len(eyes),
                "fastest_rightward_sweep": sweep,
                "rightward_band": [int(reach[0]), int(reach[-1])],
                "reset_frame": reset,
                "upward_extremum": peak,
                "reference_frames": len(pts),
                "arcs": len(tosses),
                "low_tracks_checked": len(hops),
                "right_side_arcs": int(np.sum(tosses[:, 1] >= 640)),
                "prediction": pick,
                "controls": {
                    "no_floor_gate_0.45": [
                        m["apex_frame"] for m in candidates(0.45, 8, omit_floor=True)
                    ],
                    "relaxed_1.5": candidates(1.5, 8),
                },
                "search": rows,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    search(
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(__file__).resolve().parents[1] / "environment" / "assets"
    )
