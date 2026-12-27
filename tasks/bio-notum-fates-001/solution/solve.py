"""Blind pixel-only oracle for `bio-notum-fates-001`.

Reads only /workspace/notum.mp4 and /workspace/seeds.json.
Enhances speckled confocal E-cadherin cell walls via multi-scale 2D Hessian ridge
filtering, segments cells via 256-bucket watershed with area-capped weak-seam
merging, tracks each seeded polygon using dense Farneback tissue flow, and
distinguishes mitotic new-wall birth, apical extrusion collapse, and persistence.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np
from scipy import ndimage as ndi


def read_gray_video(path: Path) -> np.ndarray:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise RuntimeError(f'Cannot open {path}')
    frames = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        frames.append(im[:, :, 0].copy())
    cap.release()
    return np.stack(frames)


def hessian_ridge(m_u8: np.ndarray) -> np.ndarray:
    mf = m_u8.astype(np.float32)
    resp = np.zeros_like(mf)
    for s in (1.4, 2.2):
        g = ndi.gaussian_filter(mf, s)
        gy, gx = np.gradient(g)
        gyy, gyx = np.gradient(gy)
        _, gxx = np.gradient(gx)
        tr = gxx + gyy
        disc = np.sqrt(np.maximum(0.0, (gxx - gyy) ** 2 + 4.0 * gyx ** 2))
        lam2 = 0.5 * (tr - disc)
        resp = np.maximum(resp, np.clip(-lam2, 0.0, None) * (s ** 2))
    p99 = float(np.percentile(resp, 99.0)) + 1e-4
    return np.clip(resp / p99 * 255.0, 0, 255).astype(np.uint8)


def segment_hessian(hr_u8: np.ndarray) -> np.ndarray:
    H, W = hr_u8.shape
    hs = ndi.gaussian_filter(hr_u8.astype(np.float32), 2.0)
    loc_min = (hs == ndi.minimum_filter(hs, size=11)) & (hs < np.percentile(hs, 65))
    markers, nb = ndi.label(loc_min)
    lab = markers.copy().astype(np.int32)
    buckets: list[list[tuple[int, int]]] = [[] for _ in range(256)]
    ys, xs = np.where(lab > 0)
    for y, x in zip(ys, xs):
        buckets[int(hr_u8[y, x])].append((int(y), int(x)))
    for level in range(256):
        q = buckets[level]
        i = 0
        while i < len(q):
            y, x = q[i]
            i += 1
            cur = lab[y, x]
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < H and 0 <= nx < W and lab[ny, nx] == 0:
                    lab[ny, nx] = cur
                    v = int(hr_u8[ny, nx])
                    buckets[v if v > level else level].append((ny, nx))

    pairs: dict[tuple[int, int], list[float]] = {}
    for dy, dx in ((0, 1), (1, 0)):
        a = lab[:H - dy, :W - dx]
        b = lab[dy:, dx:]
        diff = (a != b) & (a > 0) & (b > 0)
        ys_d, xs_d = np.where(diff)
        for y, x in zip(ys_d, xs_d):
            u, v = int(a[y, x]), int(b[y, x])
            if u > v:
                u, v = v, u
            pairs.setdefault((u, v), []).append(float(max(hr_u8[y, x], hr_u8[y + dy, x + dx])))

    parent: dict[int, int] = {}

    def find(x: int) -> int:
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    sizes = np.bincount(lab.ravel())
    cands = []
    for (u, v), vals in pairs.items():
        if len(vals) >= 3:
            wh = float(np.percentile(vals, 60))
            if wh < 62.0:
                cands.append((wh, u, v))
    cands.sort()
    for _, u, v in cands:
        ru, rv = find(u), find(v)
        if ru != rv and sizes[ru] + sizes[rv] <= 2200:
            parent[rv] = ru
            sizes[ru] += sizes[rv]
    if parent:
        lut = np.arange(nb + 1, dtype=np.int32)
        for k in range(1, nb + 1):
            lut[k] = find(k)
        lab = lut[lab]
    return lab


def shift_mask(mask: np.ndarray, dx: float, dy: float) -> np.ndarray:
    H, W = mask.shape
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return mask
    ny = np.clip(np.round(ys + dy).astype(int), 0, H - 1)
    nx = np.clip(np.round(xs + dx).astype(int), 0, W - 1)
    out = np.zeros_like(mask)
    out[ny, nx] = True
    return out


def warp_mask(mask: np.ndarray, flow: np.ndarray) -> tuple[np.ndarray, float, float]:
    ys, xs = np.where(mask)
    if len(ys) == 0:
        return mask, 0.0, 0.0
    dx = float(np.median(flow[ys, xs, 0]))
    dy = float(np.median(flow[ys, xs, 1]))
    return shift_mask(mask, dx, dy), dx, dy


def track_cell(hrs: list[np.ndarray], segs: list[np.ndarray], flows: list[np.ndarray], x0: float, y0: float) -> dict:
    T = len(hrs)
    b0 = int(segs[0][int(round(y0)), int(round(x0))])
    cur_m = (segs[0] == b0)
    last_xy = [round(x0, 1), round(y0, 1)]
    small_cnt = 0

    for t in range(T - 1):
        wm, dx, dy = warp_mask(cur_m, flows[t])
        ys, xs = np.where(wm)
        if len(xs) == 0:
            return {
                'fate': 'extrude',
                'event_frame': int(t + 1),
                'division_angle_deg': None,
                'event_xy': last_xy,
                'final_xy': None,
            }
        last_xy = [round(float(xs.mean()), 1), round(float(ys.mean()), 1)]
        area_p = int(wm.sum())
        vs, cs = np.unique(segs[t + 1][wm], return_counts=True)
        cands = []
        for v, c in zip(vs, cs):
            if v <= 0:
                continue
            bm = (segs[t + 1] == v)
            ba = int(bm.sum())
            fc = c / max(ba, 1)
            fp = c / max(area_p, 1)
            if fc >= 0.45 and fp >= 0.16:
                cands.append((int(v), ba, int(c), fc, fp, bm))
        cands.sort(key=lambda z: -z[2])

        if not cands:
            if area_p < 220 or small_cnt >= 1:
                return {
                    'fate': 'extrude',
                    'event_frame': int(t + 1),
                    'division_angle_deg': None,
                    'event_xy': last_xy,
                    'final_xy': None,
                }
            small_cnt += 1
            cur_m = wm
            continue

        if len(cands) >= 2 and (cands[0][4] + cands[1][4]) >= 0.56 and cands[1][4] >= 0.20:
            d1m, d2m = cands[0][5], cands[1][5]
            d1d = cv2.dilate(d1m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            d2d = cv2.dilate(d2m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            seam = d1d & d2d
            wall_after = float(np.percentile(hrs[t + 1][seam], 65)) if seam.sum() >= 3 else 0.0
            seam_prev = shift_mask(seam, -dx, -dy)
            wall_before = float(np.percentile(hrs[t][seam_prev], 65)) if seam_prev.sum() >= 3 else 0.0
            persists = True
            m1_f, m2_f = d1m, d2m
            for tf in range(t + 1, min(T - 1, t + 3)):
                w1, _, _ = warp_mask(m1_f, flows[tf])
                w2, _, _ = warp_mask(m2_f, flows[tf])
                v1s, c1s = np.unique(segs[tf + 1][w1], return_counts=True)
                v2s, c2s = np.unique(segs[tf + 1][w2], return_counts=True)
                b1 = int(v1s[np.argmax(c1s)]) if len(v1s) else 0
                b2 = int(v2s[np.argmax(c2s)]) if len(v2s) else 0
                if b1 == b2 or b1 == 0 or b2 == 0:
                    persists = False
                    break
                m1_f = (segs[tf + 1] == b1)
                m2_f = (segs[tf + 1] == b2)
            if persists and wall_after >= 90.0 and (wall_after - wall_before) >= 32.0:
                y1, x1 = np.where(d1m)
                y2, x2 = np.where(d2m)
                ang = float(np.degrees(np.arctan2(y2.mean() - y1.mean(), x2.mean() - x1.mean())) % 180.0)
                return {
                    'fate': 'divide',
                    'event_frame': int(t + 1),
                    'division_angle_deg': round(ang, 2),
                    'event_xy': None,
                    'final_xy': None,
                }

        cur_m = cands[0][5].copy()
        if len(cands) >= 2 and (cands[0][4] + cands[1][4]) >= 0.60 and cands[1][3] >= 0.65 and cur_m.sum() + cands[1][1] <= 1.30 * area_p:
            cur_m |= cands[1][5]
        if cur_m.sum() < 80:
            return {
                'fate': 'extrude',
                'event_frame': int(t + 1),
                'division_angle_deg': None,
                'event_xy': last_xy,
                'final_xy': None,
            }
        small_cnt = (small_cnt + 1) if cur_m.sum() < 150 else 0

    ye, xe = np.where(cur_m)
    return {
        'fate': 'persist',
        'event_frame': None,
        'division_angle_deg': None,
        'event_xy': None,
        'final_xy': [round(float(xe.mean()), 1), round(float(ye.mean()), 1)],
    }


def main():
    ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/workspace')
    mem = read_gray_video(ws / 'notum.mp4')
    seeds = json.loads((ws / 'seeds.json').read_text(encoding='utf-8'))
    hrs = [hessian_ridge(mem[t]) for t in range(len(mem))]
    segs = [segment_hessian(hrs[t]) for t in range(len(mem))]
    flows = [cv2.calcOpticalFlowFarneback(hrs[t], hrs[t + 1], None, 0.5, 3, 25, 3, 5, 1.2, 0) for t in range(len(mem) - 1)]

    out = {}
    for cid in sorted(seeds.keys()):
        x0, y0 = seeds[cid]
        out[cid] = track_cell(hrs, segs, flows, float(x0), float(y0))
    (ws / 'answer.json').write_text(json.dumps({'cells': out}, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
