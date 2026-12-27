#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
import json, os
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))


def solve_clip(mp4_path: Path) -> str:
    cap = cv2.VideoCapture(str(mp4_path))
    frames = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        frames.append(im)
    cap.release()
    assert len(frames) >= 30, f"Too few frames decoded from {mp4_path}"
    table_lum = float(cv2.cvtColor(frames[0][350:440, 200:440], cv2.COLOR_BGR2GRAY).mean())
    is_dark = table_lum < 105.0
    y_min = 232 if is_dark else 208  # strictly below the blue tray on both tabletops!

    def detect_crimson(im: np.ndarray):
        roi = im[y_min:465, 50:590]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        mask = (((hsv[:, :, 0] <= 8) | (hsv[:, :, 0] >= 168)) & (hsv[:, :, 1] >= 120) & (hsv[:, :, 2] >= 65)).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
        if mask.sum() < 25:
            return None
        num, _, stats, ctrs = cv2.connectedComponentsWithStats(mask)
        best = None
        for k in range(1, num):
            a = stats[k, cv2.CC_STAT_AREA]
            if 25 <= a <= 1800 and (best is None or a > best[2]):
                best = (float(ctrs[k][0] + 50), float(ctrs[k][1] + y_min), int(a))
        return best

    def detect_cups(im: np.ndarray):
        roi = im[y_min:475, 40:600]
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        tmask = ((hsv[:, :, 0] >= 78) & (hsv[:, :, 0] <= 108) & (hsv[:, :, 1] >= 70) & (hsv[:, :, 2] >= 70)).astype(np.uint8)
        tmask = cv2.morphologyEx(tmask, cv2.MORPH_OPEN, np.ones((4, 4), np.uint8))
        tmask = cv2.morphologyEx(tmask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        num, lbl, stats, ctrs = cv2.connectedComponentsWithStats(tmask)
        cups = []
        for k in range(1, num):
            a = stats[k, cv2.CC_STAT_AREA]
            w, h = stats[k, cv2.CC_STAT_WIDTH], stats[k, cv2.CC_STAT_HEIGHT]
            if a < 420 or a > 16000:
                continue
            if is_dark and (w > 102 or a > 3400):
                ys, xs = np.where(lbl == k)
                pts = np.stack([xs, ys], axis=1).astype(np.float32)
                if len(pts) >= 200:
                    mu = pts.mean(axis=0)
                    cov = np.cov((pts - mu).T)
                    if np.all(np.isfinite(cov)):
                        _, vecs = np.linalg.eigh(cov)
                        proj = (pts - mu) @ vecs[:, -1]
                        if (proj < 0).sum() > 80 and (proj >= 0).sum() > 80:
                            c1 = pts[proj < 0].mean(axis=0)
                            c2 = pts[proj >= 0].mean(axis=0)
                            cups.append((float(c1[0] + 40), float(c1[1] + y_min), int(a // 2)))
                            cups.append((float(c2[0] + 40), float(c2[1] + y_min), int(a // 2)))
            elif 18 <= w <= 145 and 18 <= h <= 145 and a <= 9000:
                cups.append((float(ctrs[k][0] + 40), float(ctrs[k][1] + y_min), int(a)))
        return cups

    # Scan every frame (step=1) for reliable crimson ball cover detection across any codec build
    red_vis = [detect_crimson(im) for im in frames]
    hide_fi, last_ball = None, None
    for fi in range(len(frames) - 45):
        if red_vis[fi] is not None:
            last_ball = red_vis[fi]
            if all(red_vis[j] is None for j in range(fi + 1, min(len(frames), fi + 50))):
                hide_fi = fi
                break
    if hide_fi is None:
        # Fallback: last frame where crimson ball is visible
        vis_idxs = [fi for fi, r in enumerate(red_vis) if r is not None]
        assert vis_idxs, f"No crimson ball detected in {mp4_path.name}"
        hide_fi = vis_idxs[-1]
        last_ball = red_vis[hide_fi]
    bx0, by0, _ = last_ball

    # Initialize the 3 cups from first frame with >=3 cups (selecting the 3 largest-y table cups)
    c0 = None
    for fi in range(min(30, len(frames))):
        det0 = detect_cups(frames[fi])
        if len(det0) >= 3:
            c0 = sorted(sorted(det0, key=lambda c: -c[1])[:3], key=lambda c: c[0])
            break
    assert c0 is not None and len(c0) == 3, f"Could not initialize 3 cups in {mp4_path.name}"

    pos = np.array([[c[0], c[1]] for c in c0], dtype=np.float64)
    vel = np.zeros((3, 2), dtype=np.float64)
    miss = [0, 0, 0]
    ball_cup_id = None
    for fi in range(1, len(frames)):
        det = detect_cups(frames[fi])
        pred = pos + np.array([vel[k] * (0.80 if miss[k] > 0 else 0.65) for k in range(3)])
        if det:
            darr = np.array([[d[0], d[1]] for d in det], dtype=np.float64)
            C = np.full((3, len(det)), 1e6)
            for k in range(3):
                gate = 85.0 + min(55.0, miss[k] * 12.0)
                for j in range(len(det)):
                    dist = float(np.linalg.norm(pred[k] - darr[j]))
                    if dist < gate:
                        C[k, j] = dist
            ri, cj = linear_sum_assignment(C)
            matched = set()
            for k, j in zip(ri, cj):
                if C[k, j] < 500.0:
                    step_v = (darr[j] - pos[k]) / (miss[k] + 1.0)
                    vel[k] = 0.45 * vel[k] + 0.55 * step_v
                    pos[k] = darr[j]
                    miss[k] = 0
                    matched.add(k)
            for k in range(3):
                if k not in matched:
                    miss[k] += 1
                    pos[k] = pred[k]
                    vel[k] *= 0.85
        else:
            for k in range(3):
                miss[k] += 1
                pos[k] = pred[k]
                vel[k] *= 0.85
        if fi == hide_fi:
            ball_cup_id = int(np.argmin([np.linalg.norm(pos[k] - [bx0, by0]) for k in range(3)]))
    if ball_cup_id is None:
        ball_cup_id = int(np.argmin([np.linalg.norm(pos[k] - [bx0, by0]) for k in range(3)]))
    return ["left", "center", "right"][int(np.argsort(pos[:, 0]).tolist().index(ball_cup_id))]


out = {mp4.stem: solve_clip(mp4) for mp4 in sorted((WS / "clips").glob("game_*.mp4"))}
(WS / "answer.json").write_text(json.dumps({"games": out}, indent=2) + "\n", encoding="utf-8")
PY
