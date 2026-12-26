#!/usr/bin/env python3
"""Reference physics-based non-Lambertian photometric stereo solver.

Recovers per-pixel 3D unit surface normals and pairwise dihedral angles from
calibrated 16-bit linear multi-light images using a microfacet GGX + Lambertian
reflectance model fitted with robust Cauchy nonlinear least squares.

Reads ONLY files inside --workspace (never touches tests/ or gt.json).
"""

from __future__ import annotations

import argparse
import json
import os
import cv2
import numpy as np
from scipy.optimize import least_squares


def solve_trimmed_lambertian(gray_obs: np.ndarray, L: np.ndarray, trim_lo: float = 0.20, trim_hi: float = 0.35) -> np.ndarray:
    """Initial normal estimate per pixel via percentile-trimmed linear least squares."""
    k = gray_obs.shape[0]
    k0 = int(round(k * trim_lo))
    k1 = max(k0 + 4, int(round(k * (1.0 - trim_hi))))
    order = np.argsort(gray_obs)
    idx = order[k0:k1]
    g, _, _, _ = np.linalg.lstsq(L[idx], gray_obs[idx], rcond=None)
    norm = float(np.linalg.norm(g))
    if norm < 1e-12:
        return np.array([0.0, 0.0, 1.0], dtype=np.float64)
    n = g / norm
    if n[2] < 0.0:
        n = -n
    return n


def solve_pixel_ggx_cauchy(gray_obs: np.ndarray, L: np.ndarray, H: np.ndarray, pinv_L: np.ndarray) -> np.ndarray:
    """Estimate unit surface normal at one pixel via robust microfacet GGX + diffuse fitting.

    Model:
        I_k = max(0, n . l_k) * (rho_d + rho_s * D_GGX_norm(n . h_k; alpha))
    where D_GGX_norm(mu; alpha) = alpha^4 / (mu^2 * (alpha^2 - 1) + 1)^2 has peak 1 at mu = 1.
    Cauchy robust loss downweights cast shadows and interreflections, while a mild
    parsimony penalty on rho_s prevents broad-lobe degeneracy on purely diffuse points.
    """
    scale = float(np.median(gray_obs)) + 1e-8
    yn = gray_obs / scale

    n_trim = solve_trimmed_lambertian(yn, L, trim_lo=0.20, trim_hi=0.35)
    g_l2 = pinv_L @ yn
    n_l2 = g_l2 / max(float(np.linalg.norm(g_l2)), 1e-12)
    if n_l2[2] < 0.0:
        n_l2 = -n_l2

    def residuals(params: np.ndarray) -> np.ndarray:
        theta, phi, rho_d, rho_s, alpha = params
        st = np.sin(theta)
        n = np.array([st * np.cos(phi), st * np.sin(phi), np.cos(theta)], dtype=np.float64)
        nl = np.maximum(0.0, L @ n)
        nh = np.maximum(0.0, H @ n)
        a2 = alpha * alpha
        denom = nh * nh * (a2 - 1.0) + 1.0
        d_norm = (a2 * a2) / np.maximum(denom * denom, 1e-10)
        pred = nl * (rho_d + rho_s * d_norm)
        return np.concatenate([pred - yn, np.array([0.03 * rho_s], dtype=np.float64)])

    lb = np.array([0.0, -2.0 * np.pi, 0.0, 0.0, 0.03], dtype=np.float64)
    ub = np.array([1.52, 2.0 * np.pi, 30.0, 50.0, 0.55], dtype=np.float64)

    best_cost = np.inf
    best_n = n_trim
    for n_init in (n_trim, n_l2):
        th0 = float(np.clip(np.arccos(np.clip(n_init[2], -0.999, 0.999)), 0.01, 1.48))
        ph0 = float(np.arctan2(n_init[1], n_init[0]))
        nl0 = np.maximum(0.0, L @ n_init)
        vis = nl0 > 0.2
        rd0 = float(np.median(yn[vis] / np.maximum(nl0[vis], 0.1))) if np.any(vis) else 1.0
        rd0 = float(np.clip(rd0, 0.01, 20.0))
        for rs0, alpha0 in ((0.1, 0.12), (0.8, 0.30)):
            p0 = np.array([th0, ph0, rd0, rs0, alpha0], dtype=np.float64)
            sol = least_squares(
                residuals,
                p0,
                bounds=(lb, ub),
                loss="cauchy",
                f_scale=0.06,
                max_nfev=250,
            )
            if sol.cost < best_cost:
                best_cost = float(sol.cost)
                th, ph = float(sol.x[0]), float(sol.x[1])
                best_n = np.array([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)], dtype=np.float64)

    best_n = best_n / max(float(np.linalg.norm(best_n)), 1e-12)
    return best_n


def solve_workspace(workspace_dir: str) -> dict:
    queries_path = os.path.join(workspace_dir, "queries.json")
    with open(queries_path, "r", encoding="utf-8") as f:
        queries = json.load(f)

    # Group normal queries by object_id
    by_object: dict[str, list[dict]] = {}
    for q in queries["normal_queries"]:
        by_object.setdefault(q["object_id"], []).append(q)

    normals_out: dict[str, list[float]] = {}
    normals_arr: dict[str, np.ndarray] = {}

    for oid, obj_queries in sorted(by_object.items()):
        obj_dir = os.path.join(workspace_dir, "objects", oid)
        with open(os.path.join(obj_dir, "lights.json"), "r", encoding="utf-8") as f:
            meta = json.load(f)

        lights = meta["lights"]
        k_lights = len(lights)
        L = np.zeros((k_lights, 3), dtype=np.float64)
        v = np.array(meta.get("viewing_direction", [0.0, 0.0, 1.0]), dtype=np.float64)
        v = v / np.linalg.norm(v)

        xs = np.array([q["x"] for q in obj_queries], dtype=np.int64)
        ys = np.array([q["y"] for q in obj_queries], dtype=np.int64)
        gray_mat = np.zeros((len(obj_queries), k_lights), dtype=np.float64)

        for k, linfo in enumerate(lights):
            l_vec = np.array(linfo["direction"], dtype=np.float64)
            L[k] = l_vec / np.linalg.norm(l_vec)
            intensity_rgb = np.array(linfo["intensity_rgb"], dtype=np.float64)

            img_path = os.path.join(obj_dir, linfo["image"])
            bgr = cv2.imread(img_path, cv2.IMREAD_UNCHANGED)
            if bgr is None or bgr.ndim != 3 or bgr.shape[2] != 3:
                raise RuntimeError(f"Failed to load 16-bit RGB PNG: {img_path}")
            # OpenCV reads BGR; convert to RGB and normalize to linear calibrated radiance
            rgb = bgr[ys, xs, ::-1].astype(np.float64) / 65535.0
            rad_rgb = rgb / intensity_rgb[None, :]
            gray_mat[:, k] = (
                0.2989 * rad_rgb[:, 0]
                + 0.5870 * rad_rgb[:, 1]
                + 0.1140 * rad_rgb[:, 2]
            )

        H = L + v[None, :]
        H = H / np.linalg.norm(H, axis=1, keepdims=True)
        pinv_L = np.linalg.pinv(L)

        for idx, q in enumerate(obj_queries):
            n_est = solve_pixel_ggx_cauchy(gray_mat[idx], L, H, pinv_L)
            qid = q["query_id"]
            normals_arr[qid] = n_est
            normals_out[qid] = [round(float(c), 6) for c in n_est]

    dihedrals_out: dict[str, float] = {}
    for dq in queries["dihedral_queries"]:
        pid = dq["pair_id"]
        na = np.array(normals_out[dq["query_a"]], dtype=np.float64)
        nb = np.array(normals_out[dq["query_b"]], dtype=np.float64)
        na /= np.linalg.norm(na)
        nb /= np.linalg.norm(nb)
        angle = float(np.degrees(np.arccos(np.clip(float(np.dot(na, nb)), -1.0, 1.0))))
        dihedrals_out[pid] = round(angle, 4)

    return {
        "normals": normals_out,
        "dihedral_angles_deg": dihedrals_out,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Reference non-Lambertian photometric stereo solver.")
    parser.add_argument("--workspace", default="/workspace", help="Path to workspace directory.")
    parser.add_argument("--output", default=None, help="Output JSON path (default: <workspace>/answer.json).")
    args = parser.parse_args()

    out_path = args.output or os.path.join(args.workspace, "answer.json")
    result = solve_workspace(args.workspace)
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)


if __name__ == "__main__":
    main()
