#!/usr/bin/env python3
"""Render the comm-knob-drawing-001 video from plan.json.

    python3 render.py OUT_DIR [--still FRAME ...]

Needs numpy, opencv-python-headless and an ffmpeg binary (set FFMPEG to override).
Writes OUT_DIR/input.mp4, OUT_DIR/truth.json and OUT_DIR/screen.png. The last two
hold the answer and must stay out of environment/.
"""
import json
import math
import os
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
W, H, FPS, SUB = 1920, 1080, 30, 3       # SUB: sub-frames averaged for motion blur
DEG = 120.0                              # knob degrees per grid unit
STROKE, REGRIP = 0.24, 0.25              # seconds turning, seconds letting go and re-gripping
LIFT = 0.065                             # seconds to lift clear of the knob
MAX_TURN = 70.0                          # degrees per grip
R = 150.0                                # knob radius in pixels
KNOBS = [(470.0, 640.0), (1450.0, 640.0)]
MARK_R, MARK_SIZE = 0.66 * R, 12.0       # a shallow notch in the knob's own colour
SCALE = 0.5                              # hands are shaded at half resolution
TILT = cv2.getPerspectiveTransform(
    np.float32([[0, 0], [W, 0], [W, H], [0, H]]),
    np.float32([[-12, -30], [W + 8, -18], [W + 130, H + 40], [-145, H + 55]]))


# ---------------------------------------------------------------- motion
def schedule(rng):
    """List of grips: start time, and start/end angles of both knobs in degrees."""
    path = json.loads((HERE / "plan.json").read_text())["path"]
    pos, t, grips = np.zeros(2), 0.8, []
    origin = np.array(path[0], float)
    for a, b in zip(path, path[1:]):
        a, b = (np.array(a) - origin) * DEG, (np.array(b) - origin) * DEG
        n = math.ceil(np.abs(b - a).max() / MAX_TURN)
        for i in range(1, n + 1):
            goal = a + (b - a) * i / n
            active = np.abs(b - a) > 0
            goal = np.where(active, goal + rng.normal(0, 2.0, 2), pos)   # hand error, not cumulative
            grips.append({"t": t, "from": pos.copy(), "to": goal, "active": active,
                          "grip": rng.uniform(-28, 28, 2), "late": rng.uniform(0, 0.02, 2)})
            for k in np.flatnonzero(active):         # of several comfortable grips, take the one hiding the mark most
                tries = rng.uniform(-34, 34, 10)
                grips[-1]["grip"][k] = max(tries, key=lambda g: hidden_share(k, pos[k], goal[k], g))
            pos = goal
            t += STROKE + REGRIP * rng.uniform(0.95, 1.2)
    return grips, t + 0.8


def ease(u):
    """0 to 1 with short ramps; peak speed is 1.25 times the mean."""
    u, r = min(max(u, 0.0), 1.0), 0.2
    v = 1 / (1 - r)
    if u < r:
        return v * u * u / (2 * r)
    if u > 1 - r:
        return 1 - v * (1 - u) ** 2 / (2 * r)
    return v * (u - r / 2)


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def state(grips, t, k):
    """Knob angle, hand twist (degrees clockwise) and hand openness (0 grips, 1 is clear)."""
    angle, before, after = 0.0, None, None          # before/after: (time, twist) around a free hand
    for g in grips:
        start = g["t"] + g["late"][k]
        if t >= start:
            angle = g["from"][k] + (g["to"][k] - g["from"][k]) * ease((t - start) / STROKE)
        if not g["active"][k]:
            continue
        half = (g["to"][k] - g["from"][k]) / 2
        if start <= t <= start + STROKE:
            return angle, g["grip"][k] + half * (2 * ease((t - start) / STROKE) - 1), 0.0
        if t > start:
            before = (start + STROKE, g["grip"][k] + half)
        elif after is None:
            after = (start, g["grip"][k] - half)
    if before is None or after is None:
        end, twist = before or after
        openness = smooth(abs(t - end) / LIFT)
    else:
        openness = smooth(min(t - before[0], after[0] - t) / LIFT)
        twist = before[1] + (after[1] - before[1]) * smooth((t - before[0]) / (after[0] - before[0]))
    return angle, twist * (1 - .75 * openness), openness


def hidden_share(k, start, end, grip):
    """Share of a turn during which the mark lies under the hand."""
    hits, us = 0, np.linspace(0, 1, 7)
    for u in us:
        a = math.radians(start + (end - start) * u)
        m = np.array([MARK_R * math.sin(a), -MARK_R * math.cos(a)])
        for p, q, rp, rq in pose(k, grip + (end - start) * (u - .5), 0.0):
            d = (q - p)[:2]
            w = min(max(float((m - p[:2]) @ d / (d @ d)), 0), 1)
            if np.linalg.norm(m - p[:2] - w * d) < rp + (rq - rp) * w - MARK_SIZE / 2:
                hits += 1
                break
    return hits / len(us)


# ---------------------------------------------------------------- drawing
# Right hand, relative to the knob centre in units of R (x right, y down, z up).
# Each bone: start, end, start radius, end radius, how much each end follows the twist.
BONES = [
    ((1.55, 2.9, .5), (1.05, 1.35, .75), .50, .52, 0, .25),       # forearm to wrist
    ((1.00, 1.25, .8), (.74, .10, 1.0), .56, .44, .3, .7),        # palm, index side
    ((1.15, 1.25, .8), (1.12, .22, .95), .54, .40, .3, .7),       # palm, little-finger side
    ((.70, .05, 1.0), (.10, -.62, 1.0), .22, .19, .7, .9),        # index
    ((.10, -.62, 1.0), (-.12, -.98, .55), .19, .155, .9, 1),
    ((.92, .02, 1.0), (.56, -.62, 1.0), .22, .19, .7, .9),        # middle
    ((.56, -.62, 1.0), (.36, -.99, .55), .19, .155, .9, 1),
    ((1.12, .08, .95), (.98, -.40, .95), .20, .18, .7, .9),       # ring
    ((.98, -.40, .95), (.82, -.68, .5), .18, .145, .9, 1),
    ((1.32, .30, .85), (1.30, -.12, .8), .18, .15, .7, .9),       # little finger
    ((1.30, -.12, .8), (1.12, -.32, .45), .15, .125, .9, 1),
    ((.72, .95, .85), (.02, .86, .95), .27, .21, .4, .85),        # thumb
    ((.02, .86, .95), (-.44, .82, .55), .21, .175, .85, 1),
]
TIPS = [4, 6, 8, 10, 12]
GRIP_SHIFT = np.array([-.52, -.04, 0])                         # how far the hand reaches over the knob


def turn(p, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([p[0] * c - p[1] * s, p[0] * s + p[1] * c, p[2]])


def pose(k, twist, openness):
    """Bones in pixels relative to the knob centre. Hand 0 is the mirrored left hand."""
    mirror = -1 if k == 0 else 1
    out = []
    for a, b, ra, rb, fa, fb in BONES:
        ends = []
        for p, f in ((a, fa), (b, fb)):
            q = turn(np.array(p, float), twist * f * mirror)
            q = q + GRIP_SHIFT + openness * np.array([1.25 + .32 * f, .66 + .12 * f, .25])
            ends.append(q * [mirror * R, R, R])
        out.append((*ends, ra * R, rb * R))
    return out


def shade_hand(bones, centre, size):
    """Colour and coverage of one hand on a half-resolution patch."""
    n = int(size * SCALE)
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32) / SCALE
    xs, ys = xs - centre[0], ys - centre[1]
    beta, total = 0.10, np.zeros((n, n), np.float32)
    cover = np.zeros((n, n), np.float32)
    for a, b, ra, rb in bones:
        d, pad = b - a, max(ra, rb) + 4
        lo = np.clip((np.minimum(a, b)[:2] - pad + centre) * SCALE, 0, n).astype(int)
        hi = np.clip((np.maximum(a, b)[:2] + pad + centre) * SCALE + 1, 0, n).astype(int)
        box = np.s_[lo[1]:hi[1], lo[0]:hi[0]]
        x, y = xs[box], ys[box]
        u = np.clip(((x - a[0]) * d[0] + (y - a[1]) * d[1]) / (d[0] ** 2 + d[1] ** 2 + 1e-6), 0, 1)
        dist2 = (x - a[0] - u * d[0]) ** 2 + (y - a[1] - u * d[1]) ** 2
        rad = ra + (rb - ra) * u
        inside = np.clip(rad - np.sqrt(dist2), 0, 2) / 2
        h = a[2] + u * d[2] + np.sqrt(np.maximum(rad ** 2 - dist2, 0))
        total[box] += np.where(inside > 0, np.exp(np.minimum(beta * h, 60)), 0)
        cover[box] = np.maximum(cover[box], inside)
    height = np.log(np.maximum(total, 1)) / beta
    height = cv2.GaussianBlur(height, (0, 0), 1.2)
    gx, gy = cv2.Sobel(height, cv2.CV_32F, 1, 0, scale=SCALE / 8), cv2.Sobel(height, cv2.CV_32F, 0, 1, scale=SCALE / 8)
    inv = 1 / np.sqrt(gx * gx + gy * gy + 1)
    light = np.clip((gx * .40 + gy * .50 + .77) * inv, 0, 1)
    edge = np.clip(inv, 0, 1)
    skin = np.float32([118, 152, 205])
    col = skin * (0.40 + 0.62 * light)[..., None]
    col[..., 2] += 16 * (1 - edge)
    col += 26 * (light ** 24)[..., None]
    for i in TIPS:
        a, b = bones[i][0], bones[i][1]
        d = (b - a)[:2] / (np.linalg.norm((b - a)[:2]) + 1e-6)
        c, r = b[:2] - d * bones[i][3] * .05, bones[i][3]
        px, py = xs - c[0], ys - c[1]
        nail = ((px * d[0] + py * d[1]) / (.72 * r)) ** 2 + ((-px * d[1] + py * d[0]) / (.58 * r)) ** 2
        col += np.clip((1 - nail) * 4, 0, 1)[..., None] * np.float32([26, 22, 14])
    return col, cover


def background():
    rng = np.random.default_rng(5)
    img = np.zeros((H, W, 3), np.float32) + np.float32([96, 118, 134])
    grain = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 60, sigmaY=1.5)
    img += (grain / grain.std() * 7)[..., None]
    body = np.zeros((H, W), np.uint8)
    cv2.rectangle(body, (190, -40), (1730, 860), 255, -1)
    body = cv2.GaussianBlur(cv2.dilate(body, np.ones((61, 61))), (0, 0), 3)
    shadow = cv2.GaussianBlur(np.roll(body, (22, 14), (0, 1)), (0, 0), 16)
    img *= (1 - .45 * shadow / 255)[..., None]
    a = (body / 255.0)[..., None].astype(np.float32)
    img = img * (1 - a) + np.float32([128, 92, 38]) * a * np.linspace(1.08, .9, H, dtype=np.float32)[:, None, None]
    card = np.zeros((H, W), np.uint8)
    cv2.rectangle(card, (250, -30), (1670, 395), 255, -1)
    img *= (1 - .4 * cv2.GaussianBlur(np.roll(card, 10, 0), (0, 0), 9) / 255)[..., None]
    paper = 186 + cv2.GaussianBlur(rng.normal(0, 14, (H, W)).astype(np.float32), (0, 0), 1.4)
    img[card > 0] = (paper[..., None] * np.float32([.93, .97, 1]))[card > 0]
    for x in (300, 1540):
        cv2.rectangle(img, (x, 355), (x + 90, 440), (150, 196, 208), -1, cv2.LINE_AA)
    for c in KNOBS:
        sh = np.zeros((H, W), np.uint8)
        cv2.circle(sh, (int(c[0] + 10), int(c[1] + 18)), int(R + 6), 255, -1)
        img *= (1 - .5 * cv2.GaussianBlur(sh, (0, 0), 12) / 255)[..., None]
    return img


def draw_knob(img, c, angle):
    fix = lambda p: tuple(int(round(v * 16)) for v in p)
    at = lambda r, deg: (c[0] + r * math.sin(math.radians(deg)), c[1] - r * math.cos(math.radians(deg)))
    cv2.circle(img, fix(c), int(R * 16), (176, 182, 186), -1, cv2.LINE_AA, 4)
    for i in range(30):
        cv2.line(img, fix(at(R * .90, angle + i * 12)), fix(at(R * .995, angle + i * 12)), (120, 126, 130), 5, cv2.LINE_AA, 4)
    cv2.circle(img, fix(c), int(R * .88 * 16), (206, 211, 214), -1, cv2.LINE_AA, 4)
    cv2.circle(img, fix((c[0] - 3, c[1] - 4)), int(R * .80 * 16), (218, 222, 225), -1, cv2.LINE_AA, 4)
    m = at(MARK_R, angle)
    cv2.circle(img, fix((m[0] + 1.5, m[1] + 2)), int(MARK_SIZE * 16), (225, 229, 232), -1, cv2.LINE_AA, 4)
    cv2.circle(img, fix(m), int(MARK_SIZE * 16), (203, 207, 210), -1, cv2.LINE_AA, 4)


def camera(t):
    """Perspective tilt plus slight handheld drift."""
    x = 5 * math.sin(1.1 * t) + 3 * math.sin(2.9 * t + 1)
    y = 4 * math.sin(.9 * t + 2) + 3 * math.sin(3.7 * t)
    a = math.radians(.25 * math.sin(.7 * t + .5))
    c, s = math.cos(a), math.sin(a)
    cx, cy = W / 2, H / 2
    return np.array([[c, -s, cx - c * cx + s * cy + x], [s, c, cy - s * cx - c * cy + y], [0, 0, 1]]) @ TILT


BG = None


def frame(args):
    """One finished frame, plus how much of each mark is uncovered (0 to 1)."""
    global BG
    grips, i = args
    BG = background() if BG is None else BG
    acc, seen = np.zeros((H, W, 3), np.float32), [[], []]
    for s in range(SUB):
        t = (i + .5 * s / SUB) / FPS                       # shutter open for half the frame
        img = BG.copy()
        for k, c in enumerate(KNOBS):
            angle, twist, openness = state(grips, t, k)
            wob = 3 * np.array([math.sin(1.7 * t + k), math.cos(1.3 * t + 2 * k)])
            draw_knob(img, c, angle)
            x0, y0 = int(c[0] - (560 if k == 0 else 340)), int(c[1] - 330)
            size = 900
            bones = [(a + [*wob, 0], b + [*wob, 0], ra, rb) for a, b, ra, rb in pose(k, twist, openness)]
            col, cover = shade_hand(bones, (c[0] - x0, c[1] - y0), size)
            col, cover = (cv2.resize(v, (size, size), interpolation=cv2.INTER_LINEAR) for v in (col, cover))
            X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + size, W), min(y0 + size, H)
            win = np.s_[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
            sh = cv2.GaussianBlur(cv2.resize(cv2.warpAffine(cover, np.float32([[1, 0, 12], [0, 1, 20]]), (size, size)), None, fx=.25, fy=.25), (0, 0), 4)
            sh = cv2.resize(sh, (size, size))[win][..., None]
            m = cover[win][..., None]
            roi = img[Y0:Y1, X0:X1]
            roi[:] = roi * (1 - .42 * sh) * (1 - m) + col[win] * m
            mx, my = c[0] + MARK_R * math.sin(math.radians(angle)), c[1] - MARK_R * math.cos(math.radians(angle))
            yy, xx = np.ogrid[:size, :size]
            disc = (xx - (mx - x0)) ** 2 + (yy - (my - y0)) ** 2 < MARK_SIZE ** 2
            seen[k].append(1 - float(cover[disc].mean()))
        acc += img
    img = cv2.warpPerspective(acc / SUB, camera(i / FPS), (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    noise = np.random.default_rng(1000 + i).normal(0, 2.6, (H // 2, W // 2, 3)).astype(np.float32)
    img += cv2.resize(noise, (W, H))
    return np.clip(img, 0, 255).astype(np.uint8), [float(np.mean(v)) for v in seen]


def screen(angles, path):
    """What the covered screen shows, from the knob angles actually performed."""
    p = np.array(angles) / DEG * 60
    size = (int(p[:, 0].max()) + 80, int(p[:, 1].max()) + 80)
    img = np.full((size[1], size[0], 3), 205, np.uint8)
    pts = np.stack([p[:, 0] + 40, size[1] - 40 - p[:, 1]], 1)
    cv2.polylines(img, [np.int32(pts * 16)], False, (60, 60, 60), 4, cv2.LINE_AA, 4)
    cv2.imwrite(str(path), img)


def main():
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    grips, end = schedule(np.random.default_rng(20261226))
    n = int(end * FPS)
    cv2.setNumThreads(1)
    if "--still" in sys.argv:
        for i in map(int, sys.argv[sys.argv.index("--still") + 1:]):
            cv2.imwrite(str(out / f"still{i}.png"), frame((grips, i))[0])
        print("frames in full video:", n)
        return
    cmd = [os.environ.get("FFMPEG", "ffmpeg"), "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an", "-map_metadata", "-1", "-c:v", "libx264",
           "-preset", "medium", "-crf", "26", "-threads", "4", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out / "input.mp4")]
    enc, seen = subprocess.Popen(cmd, stdin=subprocess.PIPE), []
    with Pool(int(os.environ.get("WORKERS", "8"))) as pool:
        for img, vis in pool.imap(frame, ((grips, i) for i in range(n)), chunksize=4):
            enc.stdin.write(img.tobytes())
            seen.append(vis)
    enc.stdin.close()
    assert enc.wait() == 0, "ffmpeg failed"
    angles = [[state(grips, i / FPS, k)[0] for k in (0, 1)] for i in range(n)]
    (out / "truth.json").write_text(json.dumps({"fps": FPS, "angles_deg": np.round(angles, 3).tolist(), "mark_uncovered": np.round(seen, 3).tolist()}))
    screen(angles, out / "screen.png")
    print("frames:", n)


if __name__ == "__main__":
    main()
