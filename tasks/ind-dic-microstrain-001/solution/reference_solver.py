#!/usr/bin/env python3
"""Independent sub-pixel 2D Digital Image Correlation (DIC) reference solver.

Reads ONLY the workspace assets (reference.png, case_XX.png, queries.json) and computes:
  1. Sub-pixel Lagrangian displacements (u_px, v_px) via coarse ZNCC + 2D parabolic seed
     followed by 6-DOF affine Inverse-Compositional Gauss-Newton (IC-GN) with ZNSSD
     normalization and bicubic B-spline interpolation.
  2. Gauge-region mean engineering strain tensor (eps_xx, eps_yy, gamma_xy) via exact
     Green-Gauss boundary integration (composite trapezoidal rule along the four edges
     of the rectangular gauge box using IC-GN sub-pixel displacements).
  3. Ascending load-step ordering by gauge-region mean engineering shear strain |gamma_xy|.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, spline_filter


def icgn_subset(
    ref: np.ndarray,
    gx_r: np.ndarray,
    gy_r: np.ndarray,
    def_img: np.ndarray,
    def_spline: np.ndarray,
    cx: int,
    cy: int,
    half: int = 17,
    search: int = 24,
    max_iter: int = 25,
) -> tuple[float, float, float, float, float, float]:
    """Compute sub-pixel displacement and affine displacement gradients at (cx, cy)."""
    H, W = ref.shape
    tpl = ref[cy - half : cy + half + 1, cx - half : cx + half + 1].astype(np.float32)
    y0 = max(0, cy - half - search)
    y1 = min(H, cy + half + 1 + search)
    x0 = max(0, cx - half - search)
    x1 = min(W, cx + half + 1 + search)
    roi = def_img[y0:y1, x0:x1].astype(np.float32)

    cc = cv2.matchTemplate(roi, tpl, cv2.TM_CCOEFF_NORMED)
    _, _, _, (mx, my) = cv2.minMaxLoc(cc)
    du0 = (x0 + mx) - (cx - half)
    dv0 = (y0 + my) - (cy - half)

    # 2D parabolic sub-pixel initialization on ZNCC peak
    sdx = 0.0
    sdy = 0.0
    if 0 < mx < cc.shape[1] - 1:
        cm, c0, cp = float(cc[my, mx - 1]), float(cc[my, mx]), float(cc[my, mx + 1])
        denom = 2.0 * (cm - 2.0 * c0 + cp)
        if abs(denom) > 1e-12:
            sdx = float(np.clip((cm - cp) / denom, -0.5, 0.5))
    if 0 < my < cc.shape[0] - 1:
        cm, c0, cp = float(cc[my - 1, mx]), float(cc[my, mx]), float(cc[my + 1, mx])
        denom = 2.0 * (cm - 2.0 * c0 + cp)
        if abs(denom) > 1e-12:
            sdy = float(np.clip((cm - cp) / denom, -0.5, 0.5))

    # Precompute ZNSSD reference subset & steepest-descent matrix
    dxs, dys = np.meshgrid(
        np.arange(-half, half + 1, dtype=np.float64),
        np.arange(-half, half + 1, dtype=np.float64),
    )
    f = ref[cy - half : cy + half + 1, cx - half : cx + half + 1]
    fx = gx_r[cy - half : cy + half + 1, cx - half : cx + half + 1]
    fy = gy_r[cy - half : cy + half + 1, cx - half : cx + half + 1]
    f_mean = float(f.mean())
    f_norm = float(np.sqrt(np.sum((f - f_mean) ** 2))) + 1e-12
    f_hat = (f - f_mean) / f_norm

    J = (
        np.stack([fx, fx * dxs, fx * dys, fy, fy * dxs, fy * dys], axis=-1).reshape(-1, 6)
        / f_norm
    )
    H_mat = J.T @ J + 1e-9 * np.eye(6)
    H_inv_JT = np.linalg.solve(H_mat, J.T)

    # First-order affine warp parameters: p = [u, ux, uy, v, vx, vy]
    p = np.array([du0 + sdx, 0.0, 0.0, dv0 + sdy, 0.0, 0.0], dtype=np.float64)
    for _ in range(max_iter):
        wx = cx + p[0] + (1.0 + p[1]) * dxs + p[2] * dys
        wy = cy + p[3] + p[4] * dxs + (1.0 + p[5]) * dys
        g = map_coordinates(def_spline, [wy, wx], order=3, mode="nearest", prefilter=False)
        g_mean = float(g.mean())
        g_norm = float(np.sqrt(np.sum((g - g_mean) ** 2))) + 1e-12
        res = ((g - g_mean) / g_norm - f_hat).ravel()
        dp = H_inv_JT @ res

        W_p = np.array(
            [[1.0 + p[1], p[2], p[0]], [p[4], 1.0 + p[5], p[3]], [0.0, 0.0, 1.0]],
            dtype=np.float64,
        )
        W_dp = np.array(
            [[1.0 + dp[1], dp[2], dp[0]], [dp[4], 1.0 + dp[5], dp[3]], [0.0, 0.0, 1.0]],
            dtype=np.float64,
        )
        try:
            W_new = W_p @ np.linalg.inv(W_dp)
        except np.linalg.LinAlgError:
            break
        p = np.array(
            [
                W_new[0, 2],
                W_new[0, 0] - 1.0,
                W_new[0, 1],
                W_new[1, 2],
                W_new[1, 0],
                W_new[1, 1] - 1.0,
            ],
            dtype=np.float64,
        )
        if float(np.hypot(dp[0], dp[3])) < 1e-5:
            break

    return float(p[0]), float(p[3]), float(p[1]), float(p[2]), float(p[4]), float(p[5])


def compute_gauge_strain_green_gauss(
    ref: np.ndarray,
    gx_r: np.ndarray,
    gy_r: np.ndarray,
    def_img: np.ndarray,
    def_spline: np.ndarray,
    gauge_region: dict,
    step_px: int = 10,
) -> dict[str, float]:
    """Compute exact area-averaged engineering strain tensor over the rectangular
    gauge_region via the 2D Green-Gauss (Fundamental Theorem of Calculus) boundary identity:

      mean(du/dx) = (1 / ((x2 - x1)*(y2 - y1))) * int_{y1}^{y2} [u(x2, y) - u(x1, y)] dy
      mean(dv/dy) = (1 / ((x2 - x1)*(y2 - y1))) * int_{x1}^{x2} [v(x, y2) - v(x, y1)] dx
      mean(du/dy + dv/dx) = mean(du/dy) + mean(dv/dx)
    """
    x1 = int(gauge_region["x_min"])
    x2 = int(gauge_region["x_max"])
    y1 = int(gauge_region["y_min"])
    y2 = int(gauge_region["y_max"])
    dx_span = float(x2 - x1)
    dy_span = float(y2 - y1)

    xs = np.linspace(x1, x2, int(round(dx_span / step_px)) + 1)
    ys = np.linspace(y1, y2, int(round(dy_span / step_px)) + 1)
    xs_int = [int(round(v)) for v in xs]
    ys_int = [int(round(v)) for v in ys]

    # Sample vertical edges x = x1 and x = x2
    u_left = np.empty(len(ys_int), dtype=np.float64)
    v_left = np.empty(len(ys_int), dtype=np.float64)
    u_right = np.empty(len(ys_int), dtype=np.float64)
    v_right = np.empty(len(ys_int), dtype=np.float64)
    for idx, y in enumerate(ys_int):
        u_l, v_l, *_ = icgn_subset(ref, gx_r, gy_r, def_img, def_spline, x1, y)
        u_r, v_r, *_ = icgn_subset(ref, gx_r, gy_r, def_img, def_spline, x2, y)
        u_left[idx], v_left[idx] = u_l, v_l
        u_right[idx], v_right[idx] = u_r, v_r

    # Sample horizontal edges y = y1 and y = y2
    u_top = np.empty(len(xs_int), dtype=np.float64)
    v_top = np.empty(len(xs_int), dtype=np.float64)
    u_bot = np.empty(len(xs_int), dtype=np.float64)
    v_bot = np.empty(len(xs_int), dtype=np.float64)
    for idx, x in enumerate(xs_int):
        u_t, v_t, *_ = icgn_subset(ref, gx_r, gy_r, def_img, def_spline, x, y1)
        u_b, v_b, *_ = icgn_subset(ref, gx_r, gy_r, def_img, def_spline, x, y2)
        u_top[idx], v_top[idx] = u_t, v_t
        u_bot[idx], v_bot[idx] = u_b, v_b

    ys_arr = np.asarray(ys_int, dtype=np.float64)
    xs_arr = np.asarray(xs_int, dtype=np.float64)
    area = dx_span * dy_span

    def _trapz(y_vals: np.ndarray, x_vals: np.ndarray) -> float:
        return float(np.sum(0.5 * (y_vals[:-1] + y_vals[1:]) * np.diff(x_vals)))

    mean_du_dx = _trapz(u_right - u_left, ys_arr) / area
    mean_dv_dx = _trapz(v_right - v_left, ys_arr) / area
    mean_du_dy = _trapz(u_bot - u_top, xs_arr) / area
    mean_dv_dy = _trapz(v_bot - v_top, xs_arr) / area

    return {
        "eps_xx": round(mean_du_dx, 7),
        "eps_yy": round(mean_dv_dy, 7),
        "gamma_xy": round(mean_du_dy + mean_dv_dx, 7),
    }


def solve(workspace: Path, output_path: Path) -> dict:
    queries_doc = json.loads((workspace / "queries.json").read_text(encoding="utf-8"))
    ref_img = np.asarray(Image.open(workspace / queries_doc["reference_image"]), dtype=np.float64)
    gy_r, gx_r = np.gradient(ref_img)

    gauge_region = queries_doc["gauge_region"]
    queries_by_case: dict[str, list[dict]] = {}
    for q in queries_doc["displacement_queries"]:
        queries_by_case.setdefault(q["case_id"], []).append(q)

    displacements: dict[str, dict[str, float]] = {}
    gauge_strains: dict[str, dict[str, float]] = {}

    for case_entry in queries_doc["cases"]:
        cid = case_entry["case_id"]
        def_img = np.asarray(Image.open(workspace / case_entry["deformed_image"]), dtype=np.float64)
        def_spline = spline_filter(def_img, order=3, mode="nearest")

        for q in queries_by_case.get(cid, []):
            u_px, v_px, *_ = icgn_subset(
                ref_img, gx_r, gy_r, def_img, def_spline, int(q["x_px"]), int(q["y_px"])
            )
            displacements[q["query_id"]] = {
                "u_px": round(u_px, 6),
                "v_px": round(v_px, 6),
            }

        gauge_strains[cid] = compute_gauge_strain_green_gauss(
            ref_img, gx_r, gy_r, def_img, def_spline, gauge_region, step_px=10
        )

    # Sort displacement queries cleanly by query_id
    ordered_displacements = {
        q["query_id"]: displacements[q["query_id"]] for q in queries_doc["displacement_queries"]
    }
    ordered_gauge_strains = {
        c["case_id"]: gauge_strains[c["case_id"]] for c in queries_doc["cases"]
    }

    # Ascending load-step order by mean shear strain magnitude |gamma_xy| in gauge_region
    ascending_load_order = sorted(
        ordered_gauge_strains.keys(),
        key=lambda cid: abs(ordered_gauge_strains[cid]["gamma_xy"]),
    )

    result = {
        "displacements": ordered_displacements,
        "gauge_strains": ordered_gauge_strains,
        "ascending_load_order": ascending_load_order,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Sub-pixel IC-GN 2D DIC reference solver.")
    parser.add_argument("--workspace", type=Path, default=Path("/workspace"))
    parser.add_argument("--output", type=Path, default=Path("/workspace/answer.json"))
    args = parser.parse_args()
    solve(args.workspace, args.output)


if __name__ == "__main__":
    main()
