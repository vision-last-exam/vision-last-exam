#!/usr/bin/env python3
"""Independent multi-pass window-deformation FFT PIV and vorticity inversion solver.

Reads ONLY <workspace>/queries.json and the tracer-particle PNG image pairs in
<workspace>, and writes <workspace>/answer.json.
"""

from __future__ import annotations

import argparse
import json
import os
import numpy as np
from PIL import Image
from scipy.interpolate import RectBivariateSpline
from scipy.ndimage import gaussian_filter, map_coordinates, median_filter


def subpixel_gaussian_peak(corr: np.ndarray, py: int, px: int) -> tuple[float, float]:
    """3-point Gaussian sub-pixel peak interpolation in y and x."""
    h, w = corr.shape
    eps = 1e-12

    def fit_1d(vm: float, v0: float, vp: float) -> float:
        if v0 > 0.0 and vm > 0.0 and vp > 0.0:
            lm, l0, lp = np.log(vm + eps), np.log(v0 + eps), np.log(vp + eps)
            denom = 2.0 * (lm - 2.0 * l0 + lp)
            if abs(denom) > eps:
                return float(np.clip((lm - lp) / denom, -0.5, 0.5))
        denom = 2.0 * (vm - 2.0 * v0 + vp)
        if abs(denom) <= eps:
            return 0.0
        return float(np.clip((vm - vp) / denom, -0.5, 0.5))

    dy = fit_1d(
        float(corr[(py - 1) % h, px]),
        float(corr[py, px]),
        float(corr[(py + 1) % h, px]),
    )
    dx = fit_1d(
        float(corr[py, (px - 1) % w]),
        float(corr[py, px]),
        float(corr[py, (px + 1) % w]),
    )
    return dy, dx


def multipass_fft_piv(
    img0: np.ndarray,
    img1: np.ndarray,
    passes: tuple[tuple[int, int], ...] = (
        (64, 16),
        (32, 8),
        (24, 6),
        (16, 4),
        (16, 4),
    ),
) -> tuple[np.ndarray, np.ndarray]:
    """Multi-pass iterative symmetric window-deformation FFT cross-correlation PIV.

    Coordinate convention: +x right, +y down.
    A particle at (x, y) in img0 moves to (x + u, y + v) in img1.
    """
    i0 = img0.astype(np.float64)
    i1 = img1.astype(np.float64)
    h, w = i0.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float64)

    u_dense = np.zeros((h, w), dtype=np.float64)
    v_dense = np.zeros((h, w), dtype=np.float64)

    for pass_idx, (win, step) in enumerate(passes):
        half = win // 2
        if pass_idx > 0:
            i0_w = map_coordinates(
                i0, [yy - 0.5 * v_dense, xx - 0.5 * u_dense], order=3, mode="nearest"
            )
            i1_w = map_coordinates(
                i1, [yy + 0.5 * v_dense, xx + 0.5 * u_dense], order=3, mode="nearest"
            )
        else:
            i0_w, i1_w = i0, i1

        p0 = np.pad(i0_w, half, mode="reflect")
        p1 = np.pad(i1_w, half, mode="reflect")

        ys = np.arange(half, h - half + 1, step)
        xs = np.arange(half, w - half + 1, step)
        if ys[-1] < h - half:
            ys = np.append(ys, h - half)
        if xs[-1] < w - half:
            xs = np.append(xs, w - half)

        w1d = np.hanning(win + 2)[1:-1]
        win2d = np.outer(w1d, w1d) ** 0.5

        du = np.zeros((len(ys), len(xs)), dtype=np.float64)
        dv = np.zeros((len(ys), len(xs)), dtype=np.float64)
        max_shift = win // 2 - 2 if pass_idx == 0 else min(win // 2 - 2, max(4, win // 3))
        cy = cx = win // 2

        for iy, yc in enumerate(ys):
            for ix, xc in enumerate(xs):
                a0 = p0[yc : yc + win, xc : xc + win]
                b0 = p1[yc : yc + win, xc : xc + win]
                a = (a0 - a0.mean()) * win2d
                b = (b0 - b0.mean()) * win2d
                if a.std() < 1e-6 or b.std() < 1e-6:
                    continue
                cc = np.fft.irfft2(
                    np.conj(np.fft.rfft2(a)) * np.fft.rfft2(b), s=(win, win)
                )
                cc = np.fft.fftshift(cc)
                sub = cc[
                    cy - max_shift : cy + max_shift + 1,
                    cx - max_shift : cx + max_shift + 1,
                ]
                sy, sx = divmod(int(np.argmax(sub)), sub.shape[1])
                py = cy - max_shift + sy
                px = cx - max_shift + sx
                fdy, fdx = subpixel_gaussian_peak(cc - cc.min(), py, px)
                dv[iy, ix] = (py - cy) + fdy
                du[iy, ix] = (px - cx) + fdx

        u_grid = u_dense[np.ix_(ys, xs)] + du
        v_grid = v_dense[np.ix_(ys, xs)] + dv

        # Normalized median test outlier filter (Westerweel & Scarano 2005)
        u_med = median_filter(u_grid, size=3, mode="nearest")
        v_med = median_filter(v_grid, size=3, mode="nearest")
        ru = np.abs(u_grid - u_med)
        rv = np.abs(v_grid - v_med)
        mad_u = median_filter(ru, size=3, mode="nearest") + 0.1
        mad_v = median_filter(rv, size=3, mode="nearest") + 0.1
        bad = (ru / mad_u > 2.5) | (rv / mad_v > 2.5)
        u_grid = np.where(bad, u_med, u_grid)
        v_grid = np.where(bad, v_med, v_grid)

        smooth_sig = 0.6 if pass_idx < len(passes) - 1 else 0.35
        u_grid = gaussian_filter(u_grid, smooth_sig)
        v_grid = gaussian_filter(v_grid, smooth_sig)

        kx = min(3, len(ys) - 1)
        ky = min(3, len(xs) - 1)
        u_dense = RectBivariateSpline(ys, xs, u_grid, kx=kx, ky=ky)(
            np.arange(h), np.arange(w)
        )
        v_dense = RectBivariateSpline(ys, xs, v_grid, kx=kx, ky=ky)(
            np.arange(h), np.arange(w)
        )

    return u_dense, v_dense


def detect_dominant_vortex(
    u: np.ndarray, v: np.ndarray, roi: dict, sigma: float = 5.0
) -> dict:
    """Compute spatial curl omega_z = dv/dx - du/dy and locate peak |omega_z| in ROI."""
    us = gaussian_filter(u, sigma)
    vs = gaussian_filter(v, sigma)
    du_dy, _ = np.gradient(us)
    _, dv_dx = np.gradient(vs)
    omega_z = dv_dx - du_dy

    x0, x1 = int(roi["x_min"]), int(roi["x_max"])
    y0, y1 = int(roi["y_min"]), int(roi["y_max"])
    sub = omega_z[y0 : y1 + 1, x0 : x1 + 1]
    dy, dx = divmod(int(np.argmax(np.abs(sub))), sub.shape[1])
    om_val = float(sub[dy, dx])

    return {
        "x_core": float(x0 + dx),
        "y_core": float(y0 + dy),
        "circulation_sign": "cw" if om_val > 0.0 else "ccw",
    }


def solve_workspace(workspace: str) -> dict:
    queries_path = os.path.join(workspace, "queries.json")
    with open(queries_path, "r", encoding="utf-8") as f:
        queries = json.load(f)

    out_flows = []
    for flow_cfg in queries["flows"]:
        fid = flow_cfg["flow_id"]
        p0 = os.path.join(workspace, flow_cfg["frame_t0"])
        p1 = os.path.join(workspace, flow_cfg["frame_t1"])
        img0 = np.array(Image.open(p0).convert("L"), dtype=np.float64)
        img1 = np.array(Image.open(p1).convert("L"), dtype=np.float64)

        u_dense, v_dense = multipass_fft_piv(img0, img1)

        vectors = []
        for pt in flow_cfg["query_points"]:
            x = int(pt["x"])
            y = int(pt["y"])
            vectors.append(
                {
                    "point_id": pt["point_id"],
                    "x": x,
                    "y": y,
                    "u": round(float(u_dense[y, x]), 6),
                    "v": round(float(v_dense[y, x]), 6),
                }
            )

        roi = flow_cfg["vortex_roi"]
        dom_vortex = detect_dominant_vortex(u_dense, v_dense, roi, sigma=5.0)
        x0, x1 = int(roi["x_min"]), int(roi["x_max"])
        y0, y1 = int(roi["y_min"]), int(roi["y_max"])
        roi_mean_speed = float(
            np.hypot(
                u_dense[y0 : y1 + 1, x0 : x1 + 1], v_dense[y0 : y1 + 1, x0 : x1 + 1]
            ).mean()
        )

        out_flows.append(
            {
                "flow_id": fid,
                "vectors": vectors,
                "dominant_vortex": dom_vortex,
                "roi_mean_speed": round(roi_mean_speed, 6),
            }
        )

    fastest_flow_id = max(out_flows, key=lambda item: item["roi_mean_speed"])["flow_id"]
    cw_flow_ids = sorted(
        item["flow_id"]
        for item in out_flows
        if item["dominant_vortex"]["circulation_sign"] == "cw"
    )

    answer = {
        "flows": out_flows,
        "fastest_flow_id": fastest_flow_id,
        "cw_flow_ids": cw_flow_ids,
    }
    answer_path = os.path.join(workspace, "answer.json")
    with open(answer_path, "w", encoding="utf-8") as f:
        json.dump(answer, f, indent=2)
    return answer


def main() -> None:
    parser = argparse.ArgumentParser(description="Reference multi-pass FFT PIV solver.")
    parser.add_argument("--workspace", default="/workspace", help="Workspace directory")
    args = parser.parse_args()
    solve_workspace(args.workspace)


if __name__ == "__main__":
    main()
