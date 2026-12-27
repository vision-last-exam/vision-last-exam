#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
import json, math, os, shutil, subprocess
from pathlib import Path
import cv2
import numpy as np

WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
FFMPEG = os.environ.get("VLE_FFMPEG") or shutil.which("ffmpeg")
if not FFMPEG:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()


def decode_h264_bitexact(mp4_path: Path) -> list[np.ndarray]:
    """Decode bit-exact ITU-T H.264 YUV420p and convert via pinned OpenCV (zero libswscale drift)."""
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(mp4_path), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        capture_output=True, check=True,
    ).stdout
    fsz = 720 * 1280 * 3 // 2
    n = len(raw) // fsz
    yuvs = np.frombuffer(raw, dtype=np.uint8).reshape(n, 720 * 3 // 2, 1280)
    return [cv2.cvtColor(y, cv2.COLOR_YUV2BGR_I420) for y in yuvs]


def fit_deriv(arc, t_eval: float, from_end: bool = True):
    sub = arc[-min(12, len(arc)):] if from_end else arc[:min(12, len(arc))]
    ts = np.array([p[0] - t_eval for p in sub], dtype=np.float64)
    xs = np.array([p[1] for p in sub], dtype=np.float64)
    ys = np.array([p[2] for p in sub], dtype=np.float64)
    deg = 2 if len(sub) >= 4 else 1
    cx = np.polyfit(ts, xs, deg)
    cy = np.polyfit(ts, ys, deg)
    return float(cx[-1]), float(cy[-1]), float(cx[-2]), float(cy[-2])


def solve_rally(mp4_path: Path) -> list[dict]:
    imgs = decode_h264_bitexact(mp4_path)
    grays = [cv2.cvtColor(im, cv2.COLOR_BGR2GRAY).astype(np.float32) for im in imgs]
    N = len(imgs)
    H, W = grays[0].shape
    bg_bgr = np.median(np.stack([imgs[i].astype(np.float32) for i in np.linspace(0, N - 1, 15, dtype=int)], axis=0), axis=0)

    cands = [[] for _ in range(N)]
    for t in range(N):
        d_prev = np.maximum(np.abs(grays[t] - grays[max(0, t - 1)]), np.abs(grays[t] - grays[max(0, t - 2)]))
        d_next = np.maximum(np.abs(grays[t] - grays[min(N - 1, t + 1)]), np.abs(grays[t] - grays[min(N - 1, t + 2)]))
        dm = np.minimum(d_prev, d_next) if (0 < t < N - 1) else np.maximum(d_prev, d_next)
        dbg = np.linalg.norm(imgs[t].astype(np.float32) - bg_bgr, axis=2)

        pm = cv2.morphologyEx((dbg > 34.0).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
        pm = cv2.morphologyEx(pm, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        np_c, lp, stp, _ = cv2.connectedComponentsWithStats(pm)
        big_p = np.zeros_like(pm)
        for k in range(1, np_c):
            if stp[k, cv2.CC_STAT_AREA] >= 250 or stp[k, cv2.CC_STAT_HEIGHT] >= 34:
                big_p[lp == k] = 1
        big_p = cv2.dilate(big_p, np.ones((5, 5), np.uint8))

        m = ((dm > 11.5) & (dbg > 17.0)).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        num, _, stats, ctrs = cv2.connectedComponentsWithStats(m)
        for k in range(1, num):
            a = stats[k, cv2.CC_STAT_AREA]
            w, h = stats[k, cv2.CC_STAT_WIDTH], stats[k, cv2.CC_STAT_HEIGHT]
            if not (4 <= a <= 200 and w <= 36 and h <= 36):
                continue
            cx, cy = float(ctrs[k][0]), float(ctrs[k][1])
            if not (45 <= cy <= H - 25 and 100 <= cx <= W - 100):
                continue
            if big_p[int(cy), int(cx)] > 0:
                continue
            x0, y0 = stats[k, 0], stats[k, 1]
            patch = imgs[t][y0:y0 + h, x0:x0 + w]
            if max(float(patch[:, :, 1].mean()), float(patch[:, :, 2].mean())) < 75.0:
                continue
            cands[t].append((cx, cy, a))

    raw_arcs = []
    visited_edge = set()
    for t0 in range(0, N - 2):
        for i0, (x0, y0, _) in enumerate(cands[t0]):
            for step1 in (1, 2):
                if t0 + step1 >= N:
                    continue
                for i1, (x1, y1, _) in enumerate(cands[t0 + step1]):
                    if step1 == 1 and (t0, i0, i1) in visited_edge:
                        continue
                    spd0 = math.hypot(x1 - x0, y1 - y0) / step1
                    if not (1.2 <= spd0 <= 64.0):
                        continue
                    tr = [(t0, x0, y0, i0), (t0 + step1, x1, y1, i1)]
                    while True:
                        tl, xl, yl, _ = tr[-1]
                        tp, xp, yp, _ = tr[-2]
                        dtp = tl - tp
                        vx, vy = (xl - xp) / dtp, (yl - yp) / dtp
                        if len(tr) >= 3:
                            tpp, xpp, ypp, _ = tr[-3]
                            ax = float(np.clip((vx - (xp - xpp) / (tp - tpp)) / dtp, -2.0, 2.0))
                            ay = float(np.clip((vy - (yp - ypp) / (tp - tpp)) / dtp, -0.3, 3.2))
                        else:
                            ax, ay = 0.0, 0.5
                        nxt = None
                        for gap in (1, 2, 3, 4):
                            tn = tl + gap
                            if tn >= N:
                                break
                            px = xl + vx * gap + 0.5 * ax * gap * gap
                            py = yl + vy * gap + 0.5 * ay * gap * gap
                            gate = 5.5 + 2.5 * (gap - 1)
                            bd, bj = gate, None
                            for j, (xc, yc, _) in enumerate(cands[tn]):
                                d = math.hypot(xc - px, yc - py)
                                if d < bd:
                                    bd, bj = d, j
                            if bj is not None:
                                xc, yc, _ = cands[tn][bj]
                                if (yc - yl) / gap - vy < -3.4:
                                    break
                                nxt = (tn, xc, yc, bj)
                                break
                        if nxt is None:
                            break
                        tr.append(nxt)
                    if len(tr) >= 3:
                        dt_tot = max(1, tr[-1][0] - tr[0][0])
                        dx_tot, dy_tot = abs(tr[-1][1] - tr[0][1]), abs(tr[-1][2] - tr[0][2])
                        disp = math.hypot(dx_tot, dy_tot)
                        if dy_tot < 5.0 and dx_tot > 32.0:
                            continue
                        ts = np.array([p[0] - tr[0][0] for p in tr], dtype=np.float64)
                        xs = np.array([p[1] for p in tr], dtype=np.float64)
                        ys = np.array([p[2] for p in tr], dtype=np.float64)
                        deg = 2 if len(tr) >= 5 else 1
                        rms = float(np.sqrt(np.mean((xs - np.polyval(np.polyfit(ts, xs, deg), ts)) ** 2 +
                                                    (ys - np.polyval(np.polyfit(ts, ys, deg), ts)) ** 2)))
                        if disp >= 7.0 and (disp / dt_tot) >= 1.3 and rms <= 3.2:
                            raw_arcs.append(tr)
                            for a, b in zip(tr[:-1], tr[1:]):
                                if b[0] == a[0] + 1:
                                    visited_edge.add((a[0], a[3], b[3]))

    def arc_disp(tr):
        return math.hypot(tr[-1][1] - tr[0][1], tr[-1][2] - tr[0][2])

    raw_arcs.sort(key=lambda a: (-arc_disp(a), -len(a)))
    arcs, used_pts = [], set()
    for tr in raw_arcs:
        if sum(1 for p in tr if (p[0], p[3]) in used_pts) <= 0.30 * len(tr):
            arcs.append(tr)
            for p in tr:
                used_pts.add((p[0], p[3]))

    arcs.sort(key=lambda a: (a[0][0], -arc_disp(a)))
    M = len(arcs)
    if M == 0:
        return []
    w_arc = [arc_disp(a) + 1.5 * abs(a[-1][2] - a[0][2]) + 8.0 * len(a) for a in arcs]
    dp = list(w_arc)
    prev = [-1] * M
    for i in range(M):
        a_i = arcs[i]
        t_si, x_si, y_si, _ = a_i[0]
        _, _, vx2, vy2 = fit_deriv(a_i, t_si, from_end=False)
        for j in range(i):
            a_j = arcs[j]
            t_ej, x_ej, y_ej, _ = a_j[-1]
            dt = t_si - t_ej
            if not (-2 <= dt <= 48):
                continue
            _, _, vx1, vy1 = fit_deriv(a_j, t_ej, from_end=True)
            best_d = min(
                math.hypot((x_ej + vx1 * (tm - t_ej)) - (x_si + vx2 * (tm - t_si)),
                           (y_ej + vy1 * (tm - t_ej)) - (y_si + vy2 * (tm - t_si)))
                for tm in np.linspace(t_ej - 1.5, t_si + 1.5, 17)
            )
            max_meet = 32.0 if dt <= 6 else max(50.0, 26.0 * dt)
            if best_d <= max_meet and math.hypot(x_si - x_ej, y_si - y_ej) <= max(60.0, 50.0 * max(1, dt)):
                sc = dp[j] + w_arc[i] - 0.8 * max(0, dt) - 1.0 * min(best_d, 80.0)
                if sc > dp[i]:
                    dp[i] = sc
                    prev[i] = j

    best_end = int(np.argmax(dp))
    chain = []
    cur = best_end
    while cur != -1:
        chain.append(arcs[cur])
        cur = prev[cur]
    chain.reverse()

    det = []
    for k in range(len(chain) - 1):
        a1, a2 = chain[k], chain[k + 1]
        t1, t2 = a1[-1][0], a2[0][0]
        if t2 - t1 > 10:
            continue
        best_tm, best_d, best_xy, best_v = 0.5 * (t1 + t2), 1e9, (0.0, 0.0), (0, 0, 0, 0)
        for tm in np.linspace(max(0, t1 - 2), min(N - 1, t2 + 2), 25):
            p1x, p1y, vx1, vy1 = fit_deriv(a1, tm, from_end=True)
            p2x, p2y, vx2, vy2 = fit_deriv(a2, tm, from_end=False)
            d = math.hypot(p1x - p2x, p1y - p2y)
            if d < best_d:
                best_d = d
                best_tm = tm
                best_xy = (0.5 * (p1x + p2x), 0.5 * (p1y + p2y))
                best_v = (vx1, vy1, vx2, vy2)
        vx1, vy1, vx2, vy2 = best_v
        dvy = vy2 - vy1
        dy2 = a2[-1][2] - a2[0][2]
        if dvy < -6.0 and vy2 > -21.0 and dy2 > -130.0 and (vx1 * vx2 >= -35.0) and best_d < 36.0:
            if not any(abs(best_tm - b["frame"]) <= 8 for b in det):
                det.append({
                    "frame": int(np.clip(round(best_tm), 0, N - 1)),
                    "center": [round(float(np.clip(best_xy[0], 0.0, W - 1.0)), 1),
                               round(float(np.clip(best_xy[1], 0.0, H - 1.0)), 1)],
                })
    det.sort(key=lambda b: b["frame"])
    return det


out = {mp4.stem: solve_rally(mp4) for mp4 in sorted((WS / "clips").glob("rally_*.mp4"))}
(WS / "answer.json").write_text(json.dumps({"rallies": out}, indent=2) + "\n", encoding="utf-8")
PY
