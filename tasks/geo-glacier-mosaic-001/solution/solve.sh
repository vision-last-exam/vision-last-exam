#!/usr/bin/env bash
# 100% blind reference solver for geo-glacier-mosaic-001.
# Reads ONLY /workspace/tiles/tile_01.png .. tile_25.png (zero hardcoded ground truth).
set -euo pipefail

workspace="${VLE_WORKSPACE_DIR:-/workspace}"
py_bin="${VLE_PYTHON:-python3}"

"$py_bin" - "$workspace" <<'PY'
import json
import os
import sys
import cv2
import numpy as np

workspace = sys.argv[1]
tiles_dir = os.path.join(workspace, "tiles")
N_GRID = 5
N_TILES = N_GRID * N_GRID
HALF_GAP = 14.0  # 28-px missing inter-tile gap -> 14 px extrapolation from each side

tile_names = [f"tile_{i:02d}.png" for i in range(1, N_TILES + 1)]
imgs = []
for name in tile_names:
    im = cv2.imread(os.path.join(tiles_dir, name), cv2.IMREAD_COLOR)
    if im is None:
        raise RuntimeError(f"Failed to read {name}")
    f32 = im.astype(np.float32)
    imgs.append([np.ascontiguousarray(np.rot90(f32, k)) for k in range(4)])


def extract_midgap(bgr: np.ndarray, side: str) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Extrapolate false-color moraine profiles across HALF_GAP along the local structure-tensor flow."""
    if side == "right":
        band = bgr[:, -36:, :]
    elif side == "left":
        band = bgr[:, :36, :][:, ::-1, :]
    elif side == "bottom":
        band = np.transpose(bgr[-36:, :, :], (1, 0, 2))
    elif side == "top":
        band = np.transpose(bgr[:36, :, :][::-1, :, :], (1, 0, 2))
    else:
        raise ValueError(side)

    L = band.shape[0]
    jxx = np.zeros((L, 36), dtype=np.float32)
    jyy = np.zeros((L, 36), dtype=np.float32)
    jxy = np.zeros((L, 36), dtype=np.float32)
    for ch in range(3):
        gx = cv2.Sobel(band[:, :, ch], cv2.CV_32F, 1, 0, ksize=3)
        gy = cv2.Sobel(band[:, :, ch], cv2.CV_32F, 0, 1, ksize=3)
        jxx += gx * gx
        jyy += gy * gy
        jxy += gx * gy
    jxx = cv2.GaussianBlur(jxx, (0, 0), 4.5)
    jyy = cv2.GaussianBlur(jyy, (0, 0), 4.5)
    jxy = cv2.GaussianBlur(jxy, (0, 0), 4.5)

    sxx = jxx[:, -22:].mean(axis=1)
    syy = jyy[:, -22:].mean(axis=1)
    sxy = jxy[:, -22:].mean(axis=1)

    # Minor eigenvector (iso-intensity ridge tangent) pointing outward (+x into the gap)
    th_g = 0.5 * np.arctan2(2.0 * sxy, sxx - syy)
    tx = -np.sin(th_g)
    ty = np.cos(th_g)
    flip = tx < 0
    tx = np.where(flip, -tx, tx)
    ty = np.where(flip, -ty, ty)

    coh = np.sqrt(np.maximum(0.0, (sxx - syy) ** 2 + 4.0 * sxy * sxy)) / (sxx + syy + 1e-6)
    slope = np.clip(ty / np.maximum(tx, 0.45), -1.6, 1.6) * coh
    slope = cv2.GaussianBlur(slope[:, None], (1, 17), 3.5)[:, 0]

    # Backward tangent advection to the gap midpoint
    c_out = band[:, -4:, :].mean(axis=1)
    c_out_s = cv2.GaussianBlur(c_out, (1, 7), 1.5)
    ys = np.arange(L, dtype=np.float32)
    y_src = np.clip(ys - HALF_GAP * slope, 0.0, L - 1.0)
    i0 = np.floor(y_src).astype(np.int32)
    i1 = np.minimum(i0 + 1, L - 1)
    fr = (y_src - i0)[:, None]
    adv = (1.0 - fr) * c_out_s[i0] + fr * c_out_s[i1]
    d_adv = np.gradient(adv, axis=0)
    sl = slice(16, L - 16)
    return adv[sl], d_adv[sl], slope[sl], coh[sl]


R_f = [extract_midgap(imgs[i][k], "right") for i in range(N_TILES) for k in range(4)]
L_f = [extract_midgap(imgs[i][k], "left") for i in range(N_TILES) for k in range(4)]
B_f = [extract_midgap(imgs[i][k], "bottom") for i in range(N_TILES) for k in range(4)]
T_f = [extract_midgap(imgs[i][k], "top") for i in range(N_TILES) for k in range(4)]


def make_ratio_cost(Af, Bf) -> np.ndarray:
    Aa = np.stack([x[0] for x in Af])
    Ba = np.stack([x[0] for x in Bf])
    Ad = np.stack([x[1] for x in Af])
    Bd = np.stack([x[1] for x in Bf])
    As = np.stack([x[2] for x in Af])
    Bs = np.stack([x[2] for x in Bf])
    Ac = np.stack([x[3] for x in Af])
    Bc = np.stack([x[3] for x in Bf])
    C = np.empty((N_TILES * 4, N_TILES * 4), dtype=np.float32)
    for i in range(N_TILES * 4):
        dc = np.mean(np.abs(Aa[i][None] - Ba), axis=(1, 2))
        dd = np.mean(np.abs(Ad[i][None] - Bd), axis=(1, 2))
        w = 0.5 * (Ac[i][None] + Bc)
        ds = np.mean(w * np.abs(As[i][None] + Bs), axis=1)
        C[i] = dc + 2.5 * dd + 12.0 * ds
    for t in range(N_TILES):
        C[t * 4:(t + 1) * 4, t * 4:(t + 1) * 4] = 1e6
    # Gallagher second-best mutual ratio normalization
    r2 = np.partition(C, 1, axis=1)[:, 1:2]
    c2 = np.partition(C, 1, axis=0)[1:2, :]
    R = C / (0.5 * (r2 + c2) + 1e-3)
    for t in range(N_TILES):
        R[t * 4:(t + 1) * 4, t * 4:(t + 1) * 4] = 1e6
    return R


H_cost = make_ratio_cost(R_f, L_f)
V_cost = make_ratio_cost(B_f, T_f)


def board_energy(g: np.ndarray) -> float:
    return float(np.sum(H_cost[g[:, :-1], g[:, 1:]]) + np.sum(V_cost[g[:-1, :], g[1:, :]]))


def greedy_build(rng: np.random.Generator, jitter: float = 0.0) -> np.ndarray:
    g = np.full((N_GRID, N_GRID), -1, dtype=np.int32)
    g[0, 0] = 0
    used = np.zeros(N_TILES, dtype=bool)
    used[0] = True
    for _ in range(N_TILES - 1):
        best = (1e18, 0, 0, 0)
        for r in range(N_GRID):
            for c in range(N_GRID):
                if g[r, c] != -1:
                    continue
                nbrs = []
                if c > 0 and g[r, c - 1] != -1:
                    nbrs.append(("L", g[r, c - 1]))
                if c + 1 < N_GRID and g[r, c + 1] != -1:
                    nbrs.append(("R", g[r, c + 1]))
                if r > 0 and g[r - 1, c] != -1:
                    nbrs.append(("U", g[r - 1, c]))
                if r + 1 < N_GRID and g[r + 1, c] != -1:
                    nbrs.append(("D", g[r + 1, c]))
                if not nbrs:
                    continue
                avail = np.where(~used)[0]
                states = (avail[:, None] * 4 + np.arange(4)[None, :]).ravel()
                sc = np.zeros(len(states), dtype=np.float32)
                for side, ns in nbrs:
                    if side == "L":
                        sc += H_cost[ns, states]
                    elif side == "R":
                        sc += H_cost[states, ns]
                    elif side == "U":
                        sc += V_cost[ns, states]
                    else:
                        sc += V_cost[states, ns]
                avg_sc = sc / len(nbrs) - 0.12 * (len(nbrs) - 1)
                if jitter > 0.0:
                    avg_sc = avg_sc + rng.normal(0.0, jitter, size=len(avg_sc)).astype(np.float32)
                idx = int(np.argmin(avg_sc))
                if float(avg_sc[idx]) < best[0]:
                    best = (float(avg_sc[idx]), r, c, int(states[idx]))
        _, r, c, st = best
        g[r, c] = st
        used[st // 4] = True
    return g


def polish_2opt(g: np.ndarray) -> tuple[np.ndarray, float]:
    g = g.copy()
    cells = [(r, c) for r in range(N_GRID) for c in range(N_GRID) if not (r == 0 and c == 0)]
    improved = True
    while improved:
        improved = False
        cur = board_energy(g)
        for r, c in cells:
            ti = g[r, c] // 4
            orig = g[r, c]
            best_s = orig
            best_e = cur
            for rot in range(4):
                g[r, c] = ti * 4 + rot
                e = board_energy(g)
                if e < best_e - 1e-6:
                    best_e = e
                    best_s = ti * 4 + rot
            g[r, c] = best_s
            if best_s != orig:
                cur = best_e
                improved = True
        for i in range(len(cells)):
            r1, c1 = cells[i]
            t1 = g[r1, c1] // 4
            o1 = g[r1, c1]
            for j in range(i + 1, len(cells)):
                r2, c2 = cells[j]
                t2 = g[r2, c2] // 4
                o2 = g[r2, c2]
                best_p = None
                best_e = cur - 1e-6
                for k1 in range(4):
                    g[r2, c2] = t1 * 4 + k1
                    for k2 in range(4):
                        g[r1, c1] = t2 * 4 + k2
                        e = board_energy(g)
                        if e < best_e:
                            best_e = e
                            best_p = (t2 * 4 + k2, t1 * 4 + k1)
                if best_p is not None:
                    g[r1, c1], g[r2, c2] = best_p
                    cur = best_e
                    improved = True
                    t1 = g[r1, c1] // 4
                    o1 = g[r1, c1]
                else:
                    g[r1, c1], g[r2, c2] = o1, o2
    return g, board_energy(g)


rng = np.random.default_rng(42)
best_grid, best_energy = None, 1e18
for trial in range(20):
    g0 = greedy_build(rng, jitter=0.0 if trial == 0 else 0.04 * trial)
    g1, e1 = polish_2opt(g0)
    if e1 < best_energy:
        best_energy = e1
        best_grid = g1.copy()

placements = {}
for r in range(N_GRID):
    for c in range(N_GRID):
        st = int(best_grid[r, c])
        placements[tile_names[st // 4]] = {
            "row": int(r),
            "col": int(c),
            "rotate_ccw_deg": int((st % 4) * 90),
        }

out_path = os.path.join(workspace, "answer.json")
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"placements": placements}, f, indent=2, sort_keys=True)
    f.write("\n")
print(f"Solved 5x5 glacier mosaic blindly (energy={best_energy:.4f}) -> {out_path}")
PY
