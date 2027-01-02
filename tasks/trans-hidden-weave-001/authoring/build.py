#!/usr/bin/env python3
"""Rebuild the assets and ground truth of trans-hidden-weave-001.

usage: build.py <trajectories-0820am-0835am.txt> <sb-camera7-0820am-0835am.avi> <sb-camera2-0820am-0835am.avi> <task dir> <ffmpeg>
Identity and lane come from the survey. A crossing time is the median of three readings: the survey position, the front edge
tracked on the video (measure) and the moment the lane becomes occupied at the drawn line on the video (occupied).
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, av, cv2

LINE_A, LINE_B = 540.0, 1680.0            # road coordinate (ft)
START, END, LEAD = 2507.0, 5285.0, 20     # window at line A in recording frames (10 fps), mid-gap at both ends
N_A, N_B = 2830, 3500                     # clip lengths in frames
SLOPE = {"a": (0.406, 29.2), "b": (-0.282, 483.9)}   # drawn line x = s*y + c, fitted to front bumpers (front.py)
CROP = {"a": (190, 208), "b": (100, 256)}            # first row and height kept
# The survey slipped by more than 2 s for these two vehicles at line A; time read from the video instead (frame, 10 fps)
CORRECTED_A = {791: 3797.5, 798: 3819.0}
HERE = Path(__file__).resolve().parent
CAL = json.load(open(HERE / "calib.json"))


def r2i(k, lx, ly):
    a = (np.asarray(lx, float) - 30) / 30
    b = (np.asarray(ly, float) - k["Y0"]) / k["S"]
    return np.stack([np.ones_like(a), a, b, a * b, b * b, a * a, b * b * a, b ** 3], -1) @ np.array(k["P"])


def load(path, n0, n):
    out = np.zeros((n, 480, 640, 3), np.uint8)
    with av.open(path) as f:
        for i, x in enumerate(f.decode(video=0)):
            if i >= n0 + n:
                break
            if i >= n0:
                out[i - n0] = x.to_ndarray(format="rgb24")
    return out


def survey(T, y):
    out = {}
    for v in np.unique(T[:, 0]):
        g = T[T[:, 0] == v]
        g = g[np.argsort(g[:, 1])]
        i = np.searchsorted(g[:, 3], y)
        if 0 < i < len(g):
            p, q = g[i - 1], g[i]
            w = (y - p[3]) / max(1e-6, q[3] - p[3])
            out[int(v)] = (p[1] + w * (q[1] - p[1]), int(q[4]), g)
    return out


def measure(V, n0, bg, k, line, t, g):
    """Recording frame at which the front of the vehicle reaches the drawn line."""
    s, c0 = line
    D, F = [], []
    for f in range(int(t) - 22, int(t) + 24):
        j = np.searchsorted(g[:, 1], f)
        if j >= len(g) or g[j, 1] != f or not 0 <= f - n0 < len(V):
            continue
        ly = g[j, 3] + np.arange(-26, 18, .5)
        off = np.linspace(-1.6, 1.6, 7)
        p = r2i(k, np.repeat(g[j, 2] + off[:, None], len(ly), 1), np.repeat(ly[None], 7, 0)).astype(np.float32)
        a = cv2.remap(V[f - n0], p[..., 0], p[..., 1], 1).astype(int)
        b = cv2.remap(bg, p[..., 0], p[..., 1], 1).astype(int)
        m = ((np.abs(a - b).max(2) > 30).mean(0) > .5).astype(np.uint8)
        m = cv2.morphologyEx(m[None], cv2.MORPH_CLOSE, np.ones((1, 9)))[0] > 0
        c = 36
        if not m[c]:
            q = np.flatnonzero(m[c - 10:c + 10])
            if not len(q):
                continue
            c = c - 10 + q[np.argmin(abs(q - 10))]
        e = c
        while e + 1 < len(m) and m[e + 1]:
            e += 1
        if e >= len(m) - 2:
            continue
        x, y = r2i(k, g[j, 2], ly[e])
        D.append(x - (s * y + c0))
        F.append(f)
    D, F = np.array(D), np.array(F)
    if len(D) < 8:
        return None
    n = np.argsort(abs(D))[:15]
    c = np.polyfit(F[n], D[n], 1)
    for _ in range(4):
        r = abs(D[n] - np.polyval(c, F[n]))
        h = r <= max(1.5, 1.5 * np.median(r))
        c = np.polyfit(F[n][h], D[n][h], 1)
    return float(-c[1] / c[0])


def occupied(V, bg, k, line, road):
    """Start times (clip frames) of every vehicle passage at the drawn line, per lane, from the video alone."""
    out = {}
    for l, lx in enumerate((6.9, 18.7, 30.0, 41.2, 52.9), 1):
        y = r2i(k, lx + np.linspace(-3.6, 3.6, 15), np.full(15, road))[:, 1]
        x = np.clip((line[0] * y + line[1]).round().astype(int), 0, 638)
        y = y.round().astype(int)
        hit = np.zeros((len(V), 15), bool)
        for d in (0, 1):
            hit |= np.abs(V[:, y, x + d].astype(int) - bg[y, x + d].astype(int)).max(2) > 30
        o = (hit.mean(1) > .4).astype(np.uint8)[:, None]
        o = cv2.morphologyEx(cv2.morphologyEx(o, cv2.MORPH_CLOSE, np.ones((4, 1))), cv2.MORPH_OPEN, np.ones((3, 1)))[:, 0]
        out[l] = np.flatnonzero(np.diff(np.r_[0, o].astype(int)) == 1)
    return out


def main():
    traj, v7, v2, task, ff = sys.argv[1:6]
    T = np.loadtxt(traj, usecols=(0, 1, 4, 5, 13))
    task = Path(task)
    assets = task / "environment/assets"
    n0 = int(START) - LEAD
    V = {"a": load(v7, n0, N_A), "b": load(v2, n0, N_B)}
    S = {"a": survey(T, LINE_A), "b": survey(T, LINE_B)}
    bg = {k: np.median(V[k][::25], 0).astype(np.uint8) for k in V}
    cam = {"a": CAL["7"], "b": CAL["2"]}
    occ = {c: occupied(V[c], bg[c], cam[c], SLOPE[c], LINE_A if c == "a" else LINE_B) for c in "ab"}
    rows, failed, seen = [], [], 0
    for v in S["a"]:
        if not (START - 30 < S["a"][v][0] < END + 30 and S["a"][v][1] <= 5):
            continue
        t = {}
        for c in "ab":
            if v in S[c] and S[c][v][1] <= 5:
                m = measure(V[c], n0, bg[c], cam[c], SLOPE[c], S[c][v][0], S[c][v][2])
                if m is None:
                    failed.append((v, c))
                    m = S[c][v][0]
                near = [e + n0 for e in occ[c][S[c][v][1]] if abs(e + n0 - m) < 6]
                r = [m, S[c][v][0]] + ([min(near, key=lambda e: abs(e - m))] if near else [])
                t[c] = CORRECTED_A[v] if c == "a" and v in CORRECTED_A else float(np.median(r))
        if not START <= t["a"] < END:
            continue
        seen += 1
        if "b" in t:
            rows.append({"id": v, "lane_a": S["a"][v][1], "time_a": round((t["a"] - n0) / 10, 2),
                         "lane_b": S["b"][v][1], "time_b": round((t["b"] - n0) / 10, 2),
                         "survey_minus_used_s": [round((S["a"][v][0] - t["a"]) / 10, 2), round((S["b"][v][0] - t["b"]) / 10, 2)]})
    rows.sort(key=lambda r: r["time_a"])
    ch = [{k: r[k] for k in ("lane_a", "time_a", "lane_b", "time_b")} for r in rows if r["lane_a"] != r["lane_b"]]
    with open(task / "tests/gt.json", "w") as f:
        json.dump({"changes": ch, "time_tolerance_s": 0.5}, f, indent=1)
    with open(task / "authoring/all_vehicles.json", "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(r) for r in rows) + "\n]\n")
    for c, (top, h) in CROP.items():
        p = subprocess.Popen([ff, "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"640x{h}", "-r", "10", "-i", "-",
            "-an", "-map_metadata", "-1", "-fflags", "+bitexact", "-flags:v", "+bitexact", "-c:v", "libx264", "-threads", "1",
            "-crf", "24", "-preset", "slow", "-pix_fmt", "yuv420p", str(assets / f"camera_{c}.mp4")], stdin=subprocess.PIPE)
        for x in V[c]:
            p.stdin.write(x[top:top + h].tobytes())
        p.stdin.close()
        assert p.wait() == 0
        img = V[c][0][top:top + h, :, ::-1].copy()
        line = LINE_A if c == "a" else LINE_B
        s, c0 = SLOPE[c]
        ends = [(int(round(s * y + c0)), int(round(y)) - top) for y in (r2i(cam[c], -1.0, line)[1], r2i(cam[c], 60.5, line)[1])]
        cv2.line(img, ends[0], ends[1], (255, 0, 255), 2)
        for l, x in zip(range(1, 6), (6.9, 18.7, 30.0, 41.2, 52.9)):
            q = r2i(cam[c], x, line + 26).round().astype(int)
            cv2.putText(img, str(l), (int(q[0]) - 6, int(q[1]) + 6 - top), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 0, 255), 2)
        cv2.imwrite(str(assets / f"line_{c}.png"), img)
        print(c, ends)
    print(seen, "vehicles pass A;", len(rows), "reach B in lanes 1-5;", len(ch), "changed lane; last at B", max(r["time_b"] for r in rows), "; unmeasured", failed)


main()
