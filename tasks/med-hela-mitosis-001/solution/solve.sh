#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
import json, os
from pathlib import Path
import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, maximum_filter

WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))

def build_ring_octants(rad):
    yy, xx = np.mgrid[-rad - 3:rad + 4, -rad - 3:rad + 4]
    rr = np.hypot(xx, yy)
    ang = (np.arctan2(yy, xx) + np.pi) % (2 * np.pi)
    ring = (rr >= rad - 2.5) & (rr <= rad + 2.5)
    ks = []
    for o in range(8):
        a0, a1 = o * (np.pi / 4), (o + 1) * (np.pi / 4)
        k = (ring & (ang >= a0) & (ang < a1)).astype(np.float32)
        k /= max(1.0, float(k.sum()))
        ks.append(k)
    inner = (rr <= rad - 9.0).astype(np.float32)
    inner /= max(1.0, float(inner.sum()))
    return ks, inner

MOTHER_BANK = {r: build_ring_octants(r) for r in (30, 35, 40, 45)}
DAUGHTER_BANK = {r: build_ring_octants(r) for r in (21, 25, 29)}

def compute_ring_maps(imgs, bank, q_idx=2):
    T, H, W = len(imgs), imgs[0].shape[0], imgs[0].shape[1]
    out = np.zeros((T, H, W), dtype=np.float32)
    for fi, im in enumerate(imgs):
        im_f = im.astype(np.float32)
        im_n = (im_f - np.median(im_f)) / (np.std(im_f) + 1e-6)
        bright = np.clip(im_n - 0.5, 0.0, 4.0)
        halo = np.clip(np.abs(im_n) - 0.8, 0.0, 4.0)
        best = np.zeros((H, W), dtype=np.float32)
        for _, (ks, inner) in bank.items():
            ov_b = np.stack([cv2.filter2D(bright, -1, k) for k in ks], axis=0)
            ov_h = np.stack([cv2.filter2D(halo, -1, k) for k in ks], axis=0)
            sc = 0.65 * np.sort(ov_b, axis=0)[q_idx] + 0.35 * np.sort(ov_h, axis=0)[q_idx] - 0.45 * cv2.filter2D(bright, -1, inner)
            best = np.maximum(best, sc)
        out[fi] = gaussian_filter(best, sigma=2.5)
    return out

def detect_seq(mp4_path):
    cap = cv2.VideoCapture(str(mp4_path))
    imgs = []
    while True:
        ok, im = cap.read()
        if not ok: break
        imgs.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
    cap.release()
    T, H, W = len(imgs), imgs[0].shape[0], imgs[0].shape[1]
    m_map = compute_ring_maps(imgs, MOTHER_BANK, q_idx=2)
    d_map = compute_ring_maps(imgs, DAUGHTER_BANK, q_idx=2)
    m_work = m_map.copy()
    m_work[:, :14, :] = 0.0; m_work[:, -14:, :] = 0.0; m_work[:, :, :14] = 0.0; m_work[:, :, -14:] = 0.0
    loc = (m_work == maximum_filter(m_work, size=(13, 61, 61))) & (m_work > 0.50)
    loc[:3, :, :] = False; loc[T - 3:, :, :] = False
    ts, ys, xs = np.where(loc)
    raw = sorted([(float(m_work[t_, y_, x_]), int(t_), int(x_), int(y_)) for t_, y_, x_ in zip(ts, ys, xs)], reverse=True)
    verified = []
    for _, t_pk, x0, y0 in raw:
        best_sc, best_ev = -1e9, None
        for t_div in range(t_pk + 1, min(T, t_pk + 9)):
            dm = d_map[t_div]; gain = dm - 0.75 * d_map[t_pk]
            gloc = (gain == maximum_filter(gain, size=29)) & (gain > 0.14) & (dm > 0.24)
            y_a, y_b = max(12, y0 - 80), min(H - 12, y0 + 81)
            x_a, x_b = max(12, x0 - 80), min(W - 12, x0 + 81)
            yy, xx = np.where(gloc[y_a:y_b, x_a:x_b])
            yy += y_a; xx += x_a
            pts = [(int(x), int(y), float(dm[y, x]), float(gain[y, x])) for x, y in zip(xx, yy)]
            for i in range(len(pts)):
                for j in range(i + 1, len(pts)):
                    x1, y1, v1, g1 = pts[i]; x2, y2, v2, g2 = pts[j]
                    sep = float(np.hypot(x2 - x1, y2 - y1))
                    if not (42.0 <= sep <= 105.0): continue
                    mx, my = 0.5 * (x1 + x2), 0.5 * (y1 + y2)
                    dm_ctr = float(np.hypot(mx - x0, my - y0))
                    if dm_ctr > 28.0: continue
                    furrow = min(v1, v2) - float(dm[int(round(my)), int(round(mx))])
                    if min(v1, v2) < 0.24 or min(g1, g2) < 0.14 or furrow < 0.08: continue
                    sc = min(g1, g2) + 0.6 * min(v1, v2) + 0.4 * furrow - 0.008 * dm_ctr
                    if sc > best_sc:
                        best_sc = sc
                        best_ev = (t_div, 0.5 * (mx + float(x0)), 0.5 * (my + float(y0)))
        if best_ev is not None and best_sc >= 0.36:
            if 24.0 <= best_ev[1] <= 488.0 and 24.0 <= best_ev[2] <= 488.0:
                verified.append((best_sc, best_ev))
    verified.sort(key=lambda z: -z[0])
    kept = []
    for sc, ev in verified:
        t_div, cx, cy = ev
        if any(abs(t_div - k[1][0]) <= 10 and np.hypot(cx - k[1][1], cy - k[1][2]) <= 68.0 for k in kept):
            continue
        kept.append((sc, ev))
    evs = [{"frame": int(ev[0]), "center": [round(float(ev[1]), 1), round(float(ev[2]), 1)]} for _, ev in kept]
    evs.sort(key=lambda e: (e["frame"], e["center"][0], e["center"][1]))
    return evs

out = {"sequences": {}}
for mp4 in sorted((WS / "clips").glob("seq_*.mp4")):
    out["sequences"][mp4.stem] = detect_seq(mp4)
(WS / "answer.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
PY
