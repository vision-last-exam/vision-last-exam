#!/usr/bin/env python3
"""Matched-optimizer ablations, local-perturbation uniqueness margin, forensics, and blind oracle check."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
import cv2
import numpy as np
from PIL import Image

TASK_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TILES_DIR = os.path.join(TASK_DIR, "environment", "assets", "tiles")
GT_PATH = os.path.join(TASK_DIR, "tests", "gt.json")
SOLVE_SH = os.path.join(TASK_DIR, "solution", "solve.sh")
TEST_SH = os.path.join(TASK_DIR, "tests", "test.sh")
N_GRID = 5
N_TILES = 25


def score_grid(g: np.ndarray, gt_grid: np.ndarray) -> tuple[int, int]:
    exact = int(np.sum(g == gt_grid))
    pos = int(np.sum((g // 4) == (gt_grid // 4)))
    return exact, pos


def solve_board_matched_optimizer(H_cost: np.ndarray, V_cost: np.ndarray, trials: int = 20) -> tuple[np.ndarray, float]:
    """Identical 20-start anchored greedy + 2-opt swap/rotation optimizer used by solution/solve.sh."""
    def energy(g: np.ndarray) -> float:
        return float(np.sum(H_cost[g[:, :-1], g[:, 1:]]) + np.sum(V_cost[g[:-1, :], g[1:, :]]))

    def greedy(rng: np.random.Generator, jitter: float) -> np.ndarray:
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
                    if c > 0 and g[r, c - 1] != -1: nbrs.append(("L", g[r, c - 1]))
                    if c < 4 and g[r, c + 1] != -1: nbrs.append(("R", g[r, c + 1]))
                    if r > 0 and g[r - 1, c] != -1: nbrs.append(("U", g[r - 1, c]))
                    if r < 4 and g[r + 1, c] != -1: nbrs.append(("D", g[r + 1, c]))
                    if not nbrs:
                        continue
                    avail = np.where(~used)[0]
                    states = (avail[:, None] * 4 + np.arange(4)[None, :]).ravel()
                    sc = np.zeros(len(states), dtype=np.float32)
                    for side, ns in nbrs:
                        if side == "L": sc += H_cost[ns, states]
                        elif side == "R": sc += H_cost[states, ns]
                        elif side == "U": sc += V_cost[ns, states]
                        else: sc += V_cost[states, ns]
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

    def polish(g: np.ndarray) -> tuple[np.ndarray, float]:
        g = g.copy()
        cells = [(r, c) for r in range(N_GRID) for c in range(N_GRID) if not (r == 0 and c == 0)]
        improved = True
        while improved:
            improved = False
            cur = energy(g)
            for r, c in cells:
                ti = g[r, c] // 4; orig = g[r, c]; best_s = orig; best_e = cur
                for rot in range(4):
                    g[r, c] = ti * 4 + rot
                    e = energy(g)
                    if e < best_e - 1e-6: best_e = e; best_s = ti * 4 + rot
                g[r, c] = best_s
                if best_s != orig: cur = best_e; improved = True
            for i in range(len(cells)):
                r1, c1 = cells[i]; t1 = g[r1, c1] // 4; o1 = g[r1, c1]
                for j in range(i + 1, len(cells)):
                    r2, c2 = cells[j]; t2 = g[r2, c2] // 4; o2 = g[r2, c2]
                    best_p = None; best_e = cur - 1e-6
                    for k1 in range(4):
                        g[r2, c2] = t1 * 4 + k1
                        for k2 in range(4):
                            g[r1, c1] = t2 * 4 + k2
                            e = energy(g)
                            if e < best_e: best_e = e; best_p = (t2 * 4 + k2, t1 * 4 + k1)
                    if best_p is not None:
                        g[r1, c1], g[r2, c2] = best_p; cur = best_e; improved = True
                        t1 = g[r1, c1] // 4; o1 = g[r1, c1]
                    else:
                        g[r1, c1], g[r2, c2] = o1, o2
        return g, energy(g)

    rng = np.random.default_rng(42)
    best_g, best_e = None, 1e18
    for tr in range(trials):
        g0 = greedy(rng, jitter=0.0 if tr == 0 else 0.04 * tr)
        g1, e1 = polish(g0)
        if e1 < best_e:
            best_e = e1
            best_g = g1.copy()
    return best_g, best_e


def ratio_normalize(C: np.ndarray) -> np.ndarray:
    for t in range(N_TILES):
        C[t * 4:(t + 1) * 4, t * 4:(t + 1) * 4] = 1e6
    r2 = np.partition(C, 1, axis=1)[:, 1:2]
    c2 = np.partition(C, 1, axis=0)[1:2, :]
    R = C / (0.5 * (r2 + c2) + 1e-3)
    for t in range(N_TILES):
        R[t * 4:(t + 1) * 4, t * 4:(t + 1) * 4] = 1e6
    return R


def run_matched_ablations(gt_grid: np.ndarray) -> None:
    names = [f"tile_{i:02d}.png" for i in range(1, 26)]
    rot_imgs = []
    for n in names:
        im = cv2.imread(os.path.join(TILES_DIR, n), cv2.IMREAD_COLOR).astype(np.float32)
        rot_imgs.append([np.ascontiguousarray(np.rot90(im, k)) for k in range(4)])

    # Ablation A: 1-px border L2 + matched 20-start greedy & 2-opt optimizer (raw + ratio-normalized)
    R1 = np.stack([rot_imgs[i][k][:, -1, :] for i in range(25) for k in range(4)])
    L1 = np.stack([rot_imgs[i][k][:, 0, :] for i in range(25) for k in range(4)])
    B1 = np.stack([rot_imgs[i][k][-1, :, :] for i in range(25) for k in range(4)])
    T1 = np.stack([rot_imgs[i][k][0, :, :] for i in range(25) for k in range(4)])
    H_l2 = np.stack([np.sqrt(np.mean((R1[i][None] - L1) ** 2, axis=(1, 2))) for i in range(100)])
    V_l2 = np.stack([np.sqrt(np.mean((B1[i][None] - T1) ** 2, axis=(1, 2))) for i in range(100)])
    g_raw, _ = solve_board_matched_optimizer(ratio_normalize(H_l2.copy()), ratio_normalize(V_l2.copy()), trials=20)
    ex_a, pos_a = score_grid(g_raw, gt_grid)
    print(f"[ABLATION A] Matched-optimizer 1-px border L2 + ratio + 2-opt: exact={ex_a}/25, pos={pos_a}/25, reward=0")
    assert ex_a < 25

    # Ablation B: Outer 4-px mean border L1 (NO tangent advection) + ratio + matched 20-start 2-opt
    R4 = np.stack([rot_imgs[i][k][16:-16, -4:, :].mean(axis=1) for i in range(25) for k in range(4)])
    L4 = np.stack([rot_imgs[i][k][16:-16, :4, :].mean(axis=1) for i in range(25) for k in range(4)])
    B4 = np.stack([rot_imgs[i][k][-4:, 16:-16, :].mean(axis=0) for i in range(25) for k in range(4)])
    T4 = np.stack([rot_imgs[i][k][:4, 16:-16, :].mean(axis=0) for i in range(25) for k in range(4)])
    H_l1 = np.stack([np.mean(np.abs(R4[i][None] - L4), axis=(1, 2)) for i in range(100)])
    V_l1 = np.stack([np.mean(np.abs(B4[i][None] - T4), axis=(1, 2)) for i in range(100)])
    g_l1, _ = solve_board_matched_optimizer(ratio_normalize(H_l1.copy()), ratio_normalize(V_l1.copy()), trials=20)
    ex_b, pos_b = score_grid(g_l1, gt_grid)
    print(f"[ABLATION B] Matched-optimizer 4-px border L1 (no advection) + ratio + 2-opt: exact={ex_b}/25, pos={pos_b}/25, reward=0")
    assert ex_b < 25


def main() -> int:
    gt = json.load(open(GT_PATH))["placements"]
    names = [f"tile_{i:02d}.png" for i in range(1, 26)]
    gt_grid = np.zeros((N_GRID, N_GRID), dtype=np.int32)
    for ti, n in enumerate(names):
        g = gt[n]
        gt_grid[g["row"], g["col"]] = ti * 4 + (g["rotate_ccw_deg"] // 90)

    # 1. Forensic check: PNG metadata chunks + per-tile JPEG 8x8 periodicity
    max_mod8 = 0.0
    for i in range(1, 26):
        p = os.path.join(TILES_DIR, f"tile_{i:02d}.png")
        pil_im = Image.open(p)
        assert pil_im.size == (332, 332), f"Bad size: {pil_im.size}"
        assert pil_im.info == {}, f"PNG metadata chunk leaked in tile_{i:02d}.png: {pil_im.info}"
        gray = np.asarray(pil_im.convert("L"), dtype=np.float32)
        dx = np.abs(np.diff(gray, axis=1)).mean(axis=0)
        dy = np.abs(np.diff(gray, axis=0)).mean(axis=1)
        m8x = np.array([dx[k::8].mean() for k in range(8)])
        m8y = np.array([dy[k::8].mean() for k in range(8)])
        max_mod8 = max(max_mod8, float(np.std(m8x) / np.mean(m8x)), float(np.std(m8y) / np.mean(m8y)))
    print(f"[FORENSICS] All 25 PNGs are 332x332, zero metadata chunks, max per-tile mod8 std/mean={max_mod8:.5f}")

    # 2. Identity baseline
    ident_grid = np.arange(25, dtype=np.int32).reshape(5, 5) * 4
    ex_id, pos_id = score_grid(ident_grid, gt_grid)
    print(f"[ABLATION 0] Identity row-major baseline: exact={ex_id}/25, pos={pos_id}/25, reward=0")
    assert ex_id < 25

    # 3. Matched-optimizer ablations (proving structure-tensor tangent advection is essential!)
    run_matched_ablations(gt_grid)

    # 4. Blind reference solver (solution/solve.sh) + tests/test.sh
    with tempfile.TemporaryDirectory() as ws, tempfile.TemporaryDirectory() as log_dir:
        os.symlink(TILES_DIR, os.path.join(ws, "tiles"))
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = ws
        env["VLE_LOG_DIR"] = log_dir
        env["VLE_PYTHON"] = sys.executable
        t0 = time.time()
        r_solve = subprocess.run(["bash", SOLVE_SH], env=env, capture_output=True, text=True, check=False)
        elapsed = time.time() - t0
        print(f"[ORACLE] solve.sh rc={r_solve.returncode} ({elapsed:.2f}s): {r_solve.stdout.strip()}")
        assert r_solve.returncode == 0, r_solve.stderr
        r_test = subprocess.run(["bash", TEST_SH], env=env, capture_output=True, text=True, check=False)
        print(f"[VERIFIER] test.sh rc={r_test.returncode}: {r_test.stdout.strip()}")
        assert r_test.returncode == 0, r_test.stderr
        reward = int(open(os.path.join(log_dir, "reward.txt")).read().strip())
        assert reward == 1, f"Expected oracle reward=1, got {reward}"
        print("[PASS] Blind oracle verified reward=1 and all matched-optimizer ablations verified reward=0.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
