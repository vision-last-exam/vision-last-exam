#!/usr/bin/env python3
"""100% Walls-Only Blind 3D Stratigraphic Reference Solver for geo-seismic-fence-001.

Reads ONLY /workspace/fence_01.png .. fence_12.png and /workspace/slice_A.png .. slice_X.png
(ZERO hidden interior volume, ZERO ground truth, ZERO hardcoded decoy shift).

Physical inversion pipeline:
1. Extract the four native 96x128 outer vertical walls (N, S, W, E) from each fence PNG
   and verify exact shared corner traces.
2. Unwrap the four walls into a closed periodic 380x128 perimeter cylinder, estimate local
   reflection dip p = dt/ds and structural coherence via a periodic 2D structure tensor, and
   solve the sparse closed-loop Relative Geological Time (RGT) linear system for tau(s, t).
3. Invert tau(s, t) into closed perimeter horizon curves t(s; tau_k) and amplitudes A(s; tau_k).
4. Interpolate every 3D horizon surface t(x, y; tau_k) across the interior [20:76, 20:76] via
   transfinite Coons patch and horizon amplitude A(x, y; tau_k) via inverse-distance weighting,
   then invert monotonically in depth to reconstruct the full 3D interior volume V_hat(x, y, t).
5. Score all 24 candidates against V_hat(x, y, t) at target depth t*=64 and across off-depths
   (|t - 64| >= 10), then solve the exact 24-slot joint injective assignment (12 true slots at
   t*=64 + 12 off-depth decoy slots from the same 12 blocks per instruction.md).
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage, optimize, sparse
from scipy.sparse.linalg import spsolve

B_XY = 96
B_T = 128
TM = 64
G = 20
SL = B_XY - 2 * G  # 56
PANEL_BOXES = {
    "N": (24, 52),
    "S": (168, 52),
    "W": (24, 248),
    "E": (168, 248),
}


def pcorr(a: np.ndarray, b: np.ndarray) -> float:
    x = a.ravel().astype(np.float64) - float(a.mean())
    y = b.ravel().astype(np.float64) - float(b.mean())
    den = float(np.linalg.norm(x) * np.linalg.norm(y))
    return float(np.dot(x, y) / den) if den > 1e-12 else 0.0


def load_walls(path: Path) -> dict[str, np.ndarray]:
    im = np.array(Image.open(path), dtype=np.uint8)
    if im.shape != (400, 288):
        raise ValueError(f"{path.name}: expected shape (400, 288), got {im.shape}")
    walls = {k: im[py : py + B_T, px : px + B_XY].T.astype(np.float64) for k, (px, py) in PANEL_BOXES.items()}
    if not (
        np.array_equal(walls["N"][0], walls["W"][0])
        and np.array_equal(walls["N"][-1], walls["E"][0])
        and np.array_equal(walls["S"][0], walls["W"][-1])
        and np.array_equal(walls["S"][-1], walls["E"][-1])
    ):
        raise ValueError(f"{path.name}: corner trace mismatch")
    return walls


def load_slice(path: Path) -> np.ndarray:
    im = np.array(Image.open(path), dtype=np.uint8)
    if im.shape != (SL, SL):
        raise ValueError(f"{path.name}: expected shape ({SL}, {SL}), got {im.shape}")
    # Transpose so axis 0 = x (W->E) and axis 1 = y (N->S)
    return im.T.astype(np.float64)


def unwrap_perimeter(walls: dict[str, np.ndarray]) -> np.ndarray:
    """Clockwise periodic 4-wall cylinder of shape (4*(B_XY-1), B_T) = (380, 128)."""
    N, S, W, E = walls["N"], walls["S"], walls["W"], walls["E"]
    return np.concatenate([N[:-1, :], E[:-1, :], S[:0:-1, :], W[:0:-1, :]], axis=0)


def extract_wall_curves(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    M = B_XY - 1
    N_c = np.concatenate([arr[0:M], arr[M : M + 1]], axis=0)
    E_c = np.concatenate([arr[M : 2 * M], arr[2 * M : 2 * M + 1]], axis=0)
    S_c = np.concatenate([arr[2 * M : 3 * M], arr[3 * M : 3 * M + 1]], axis=0)[::-1]
    W_c = np.concatenate([arr[3 * M : 4 * M], arr[0:1]], axis=0)[::-1]
    return N_c, S_c, W_c, E_c


def dip_periodic_2d(
    perim: np.ndarray,
    sg: float = 1.5,
    st: tuple[float, float] = (6.0, 3.0),
) -> tuple[np.ndarray, np.ndarray]:
    """Periodic 2D structure-tensor dip p = dt/ds and linearity coherence on the 4-wall cylinder."""
    L, _ = perim.shape
    pad = 24
    padded = np.concatenate([perim[-pad:], perim, perim[:pad]], axis=0)
    smooth = ndimage.gaussian_filter(padded, sg)
    gs = np.gradient(smooth, axis=0)
    gt = np.gradient(smooth, axis=1)
    Jss = ndimage.gaussian_filter(gs * gs, st)
    Jst = ndimage.gaussian_filter(gs * gt, st)
    Jtt = ndimage.gaussian_filter(gt * gt, st)
    tr = Jss + Jtt
    det = np.maximum(Jss * Jtt - Jst * Jst, 0.0)
    disc = np.sqrt(np.maximum(0.25 * tr * tr - det, 0.0))
    lam_max = 0.5 * tr + disc
    lam_min = 0.5 * tr - disc
    vs = Jtt - lam_min
    vt = -Jst
    dip = np.where(np.abs(vs) > 1e-8, vt / np.where(np.abs(vs) > 1e-8, vs, 1.0), 0.0)
    dip = np.clip(dip, -3.0, 3.0)
    coh = np.clip((lam_max - lam_min) / (lam_max + lam_min + 1e-8), 0.0, 1.0)
    return dip[pad : pad + L], coh[pad : pad + L]


def solve_periodic_rgt(
    perim: np.ndarray,
    sg: float = 1.5,
    st: tuple[float, float] = (6.0, 3.0),
    lam_t: float = 0.12,
    lam_s2: float = 0.03,
) -> np.ndarray:
    """Solve sparse closed-loop periodic Relative Geological Time tau(s, t) on the 4 walls."""
    L, T = perim.shape
    dip, coh = dip_periodic_2d(perim, sg=sg, st=st)
    N = L * T
    ss, tt = np.meshgrid(np.arange(L), np.arange(T), indexing="ij")
    ss_f, tt_f = ss.ravel(), tt.ravel()
    id0 = ss_f * T + tt_f
    id_sp = ((ss_f + 1) % L) * T + tt_f
    id_sm = ((ss_f - 1) % L) * T + tt_f
    id_tp = ss_f * T + np.minimum(tt_f + 1, T - 1)
    id_tm = ss_f * T + np.maximum(tt_f - 1, 0)
    id_sp_tp = ((ss_f + 1) % L) * T + np.minimum(tt_f + 1, T - 1)
    id_sp_tm = ((ss_f + 1) % L) * T + np.maximum(tt_f - 1, 0)

    p_mid = 0.5 * (dip + np.roll(dip, -1, axis=0)).ravel()
    w_mid = np.sqrt(0.5 * (np.maximum(coh, 0.05) + np.roll(np.maximum(coh, 0.05), -1, axis=0))).ravel()
    dt_scale = np.where((tt_f > 0) & (tt_f < T - 1), 0.5, 1.0)

    r1 = np.arange(N)
    A1 = sparse.coo_matrix(
        (
            np.concatenate([
                w_mid,
                -w_mid,
                0.5 * w_mid * p_mid * dt_scale,
                -0.5 * w_mid * p_mid * dt_scale,
                0.5 * w_mid * p_mid * dt_scale,
                -0.5 * w_mid * p_mid * dt_scale,
            ]),
            (np.tile(r1, 6), np.concatenate([id_sp, id0, id_tp, id_tm, id_sp_tp, id_sp_tm])),
        ),
        shape=(N, N),
    )
    b1 = -w_mid * p_mid

    mask_t = tt_f < T - 1
    nt_eq = int(np.sum(mask_t))
    r2 = np.arange(nt_eq)
    wt = math.sqrt(lam_t)
    A2 = sparse.coo_matrix(
        (
            np.concatenate([np.full(nt_eq, wt), np.full(nt_eq, -wt)]),
            (np.tile(r2, 2), np.concatenate([id_tp[mask_t], id0[mask_t]])),
        ),
        shape=(nt_eq, N),
    )
    b2 = np.zeros(nt_eq)

    ws2 = math.sqrt(lam_s2)
    A3 = sparse.coo_matrix(
        (
            np.concatenate([np.full(N, ws2), np.full(N, -2.0 * ws2), np.full(N, ws2)]),
            (np.tile(r1, 3), np.concatenate([id_sp, id0, id_sm])),
        ),
        shape=(N, N),
    )
    b3 = np.zeros(N)

    # Sparse single-column gauge pin (zero dense fill-in), then center mean_s(u) = 0
    t_only = np.arange(T)
    A4 = sparse.coo_matrix((np.full(T, 0.1), (t_only, t_only)), shape=(T, N))
    b4 = np.zeros(T)

    A = sparse.vstack([A1, A2, A3, A4], format="csr")
    b = np.concatenate([b1, b2, b3, b4])
    u = spsolve((A.T @ A).tocsc(), A.T @ b).reshape(L, T)
    u = u - u.mean(axis=0, keepdims=True)
    tau = u + tt
    t_grid = np.arange(T, dtype=np.float64)
    return np.maximum.accumulate(tau, axis=1) + 1e-4 * t_grid[None, :]


def reconstruct_interior_volume(
    walls: dict[str, np.ndarray],
    sg: float = 1.5,
    st: tuple[float, float] = (6.0, 3.0),
    lam_t: float = 0.12,
    lam_s2: float = 0.03,
    n_tau: int = 200,
) -> np.ndarray:
    """Reconstruct interior 3D seismic volume V_hat[56, 56, 128] strictly from the 4 outer walls."""
    perim = unwrap_perimeter(walls)
    L, T = perim.shape
    t_grid = np.arange(T, dtype=np.float64)
    tau_mono = solve_periodic_rgt(perim, sg=sg, st=st, lam_t=lam_t, lam_s2=lam_s2)

    tau_min = float(np.percentile(tau_mono[:, 0], 1)) - 5.0
    tau_max = float(np.percentile(tau_mono[:, -1], 99)) + 5.0
    tau_axis = np.linspace(tau_min, tau_max, n_tau)

    t_perim = np.array([np.interp(tau_axis, tau_mono[s], t_grid) for s in range(L)], dtype=np.float64)
    A_perim = np.array([np.interp(t_perim[s], t_grid, perim[s]) for s in range(L)], dtype=np.float64)

    tN, tS, tW, tE = extract_wall_curves(t_perim)
    AN, AS, AW, AE = extract_wall_curves(A_perim)

    xs = np.arange(G, B_XY - G, dtype=np.float64)
    ys = np.arange(G, B_XY - G, dtype=np.float64)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    u = X / (B_XY - 1.0)
    v = Y / (B_XY - 1.0)

    dN = 1.0 / (Y + 1.0) ** 2
    dS = 1.0 / (B_XY - 1.0 - Y + 1.0) ** 2
    dW = 1.0 / (X + 1.0) ** 2
    dE = 1.0 / (B_XY - 1.0 - X + 1.0) ** 2
    d_sum = dN + dS + dW + dE

    t_int = np.zeros((SL, SL, n_tau), dtype=np.float64)
    A_int = np.zeros((SL, SL, n_tau), dtype=np.float64)
    for k in range(n_tau):
        cN = tN[G : B_XY - G, k][:, None]
        cS = tS[G : B_XY - G, k][:, None]
        cW = tW[G : B_XY - G, k][None, :]
        cE = tE[G : B_XY - G, k][None, :]
        t_int[:, :, k] = (
            (1.0 - v) * cN
            + v * cS
            + (1.0 - u) * cW
            + u * cE
            - (
                (1.0 - u) * (1.0 - v) * tN[0, k]
                + u * (1.0 - v) * tN[-1, k]
                + (1.0 - u) * v * tS[0, k]
                + u * v * tS[-1, k]
            )
        )
        A_int[:, :, k] = (
            dN * AN[G : B_XY - G, k][:, None]
            + dS * AS[G : B_XY - G, k][:, None]
            + dW * AW[G : B_XY - G, k][None, :]
            + dE * AE[G : B_XY - G, k][None, :]
        ) / d_sum

    t_int = np.maximum.accumulate(t_int, axis=2) + 1e-5 * np.arange(n_tau)[None, None, :]
    V_hat = np.zeros((SL, SL, T), dtype=np.float64)
    for ix in range(SL):
        for iy in range(SL):
            V_hat[ix, iy] = np.interp(t_grid, t_int[ix, iy], A_int[ix, iy])
    return V_hat


def solve_workspace(
    workspace: Path,
    sg: float = 1.5,
    st: tuple[float, float] = (6.0, 3.0),
    lam_t: float = 0.12,
    lam_s2: float = 0.03,
    min_off_dt: int = 10,
) -> tuple[dict[str, str], dict[str, str], np.ndarray, np.ndarray]:
    """Solve the full 12-into-24 matching problem strictly from workspace PNG assets."""
    fences = [f"fence_{i:02d}" for i in range(1, 13)]
    cands = [f"slice_{chr(ord('A') + i)}" for i in range(24)]
    walls_all = [load_walls(workspace / f"{fid}.png") for fid in fences]
    slices_all = [load_slice(workspace / f"{sid}.png") for sid in cands]

    n, m = len(fences), len(cands)
    t_vals = np.arange(16, 113)
    t64_idx = int(np.where(t_vals == TM)[0][0])
    off_mask = np.abs(t_vals - TM) >= min_off_dt

    R = np.zeros((n, m, len(t_vals)), dtype=np.float64)
    for i in range(n):
        V_hat = reconstruct_interior_volume(walls_all[i], sg=sg, st=st, lam_t=lam_t, lam_s2=lam_s2)
        for ti, t in enumerate(t_vals):
            vt = V_hat[:, :, t]
            for j in range(m):
                R[i, j, ti] = pcorr(vt, slices_all[j])

    sim_64 = R[:, :, t64_idx]
    sim_off = np.max(R[:, :, off_mask], axis=2)

    # Joint 24-slot assignment: 12 target slots at t*=64 + 12 same-block off-depth decoy slots
    cost_24 = np.vstack([sim_64, sim_off])
    row_ind, col_ind = optimize.linear_sum_assignment(-cost_24)
    pred_true = {fences[int(r)]: cands[int(c)] for r, c in zip(row_ind, col_ind, strict=True) if r < n}
    pred_decoy = {fences[int(r - n)]: cands[int(c)] for r, c in zip(row_ind, col_ind, strict=True) if r >= n}
    return dict(sorted(pred_true.items())), dict(sorted(pred_decoy.items())), sim_64, sim_off


def main() -> int:
    parser = argparse.ArgumentParser(description="Walls-only 3D Periodic-RGT + Coons reference solver")
    parser.add_argument("--workspace", type=Path, default=Path("/workspace"))
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--sg", type=float, default=1.5)
    parser.add_argument("--st-s", type=float, default=6.0)
    parser.add_argument("--st-t", type=float, default=3.0)
    parser.add_argument("--lam-t", type=float, default=0.12)
    parser.add_argument("--lam-s2", type=float, default=0.03)
    args = parser.parse_args()

    out_path = args.output if args.output is not None else args.workspace / "answer.json"
    pred_true, _, _, _ = solve_workspace(
        args.workspace,
        sg=args.sg,
        st=(args.st_s, args.st_t),
        lam_t=args.lam_t,
        lam_s2=args.lam_s2,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(pred_true, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
