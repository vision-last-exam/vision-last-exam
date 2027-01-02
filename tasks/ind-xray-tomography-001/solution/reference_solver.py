#!/usr/bin/env python3
"""
Independent reference solver for ind-xray-tomography-001.

Reads ONLY the 16-bit PNG sinograms and geometry.json in --workspace,
performs exact flat-detector fan-beam Filtered Back-Projection (FBP),
and extracts all required physical CT metrology metrics to answer.json.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import (
    binary_closing,
    binary_dilation,
    binary_erosion,
    binary_fill_holes,
    binary_opening,
    distance_transform_edt,
    gaussian_filter,
    label,
)


def disk_struct(radius_mm: float, pix_mm: float) -> np.ndarray:
    rad = max(1, int(round(radius_mm / pix_mm)))
    yy, xx = np.ogrid[-rad : rad + 1, -rad : rad + 1]
    return (xx * xx + yy * yy) <= rad * rad


def load_sinogram(workspace: str, spec: dict) -> np.ndarray:
    png_path = os.path.join(workspace, spec["sinogram_file"])
    img = np.array(Image.open(png_path), dtype=np.float64)
    scale = float(spec["attenuation_scale"])
    offset = float(spec["attenuation_offset"])
    return img * scale + offset


def fanbeam_fbp(
    sino: np.ndarray,
    spec: dict,
    out_size: int = 512,
    filter_type: str = "shepp-logan",
) -> tuple[np.ndarray, np.ndarray, np.ndarray, float]:
    """
    Flat-detector collinear fan-beam Filtered Back-Projection (Kak & Slaney).
    Uses exact right-handed Cartesian ray geometry:
      S(theta) = (D_so cos(theta), D_so sin(theta))
      C(theta) = (-D_od cos(theta), -D_od sin(theta))
      u(theta) = (-sin(theta), cos(theta))
      P_i(theta) = C(theta) + (i - det_center) * det_pitch * u(theta)
    Returns (recon_mm_inv, x_coords, y_coords, pix_mm).
    """
    n_det, n_ang = sino.shape
    D_so = float(spec["source_to_origin_mm"])
    D_sd = float(spec["source_to_detector_mm"])
    det_pitch = float(spec["detector_pixel_pitch_mm"])
    det_center = float(spec["detector_center_index"])
    angles_deg = np.asarray(spec["angles_deg"], dtype=np.float64)
    fov_mm = float(spec["recommended_fov_mm"])

    mag = D_sd / D_so
    dt = det_pitch / mag
    t_coords = (np.arange(n_det, dtype=np.float64) - det_center) * dt

    # 1. Cosine pre-weighting: D_so / sqrt(D_so^2 + t^2)
    cos_w = D_so / np.sqrt(D_so * D_so + t_coords * t_coords)
    weighted = sino * cos_w[:, None]

    # 2. Exact spatial-domain Ram-Lak kernel (zero-padded FFT convolution) + optional window
    nfft = 1 << int(np.ceil(np.log2(2 * n_det)))
    idx = np.fft.fftfreq(nfft) * nfft
    h = np.zeros(nfft, dtype=np.float64)
    h[0] = 1.0 / (4.0 * dt)
    odd = (np.abs(np.round(idx)) % 2) == 1
    h[odd] = -1.0 / (np.pi * np.pi * (idx[odd] ** 2) * dt)
    H = np.real(np.fft.rfft(h))
    freqs = np.fft.rfftfreq(nfft)
    if filter_type == "shepp-logan":
        H = H * np.sinc(freqs)
    elif filter_type == "hann":
        H = H * 0.5 * (1.0 + np.cos(2.0 * np.pi * freqs))
    elif filter_type == "cosine":
        H = H * np.cos(np.pi * freqs)
    elif filter_type == "ram-lak":
        pass
    else:
        raise ValueError(f"Unsupported filter_type: {filter_type}")

    P = np.fft.rfft(weighted, n=nfft, axis=0)
    q = np.fft.irfft(P * H[:, None], n=nfft, axis=0)[:n_det, :]
    q32 = np.ascontiguousarray(q, dtype=np.float32)

    # 3. Distance-weighted fan-beam backprojection onto right-handed (+x right, +y up) grid
    pix_mm = fov_mm / float(out_size)
    x_coords = (np.arange(out_size, dtype=np.float64) - (out_size - 1) / 2.0) * pix_mm
    y_coords = -x_coords
    X, Y = np.meshgrid(x_coords.astype(np.float32), y_coords.astype(np.float32))

    thetas = np.deg2rad(angles_deg)
    d_theta = 2.0 * np.pi / float(n_ang)
    inv_Dso = np.float32(1.0 / D_so)
    inv_dt = np.float32(1.0 / dt)
    dc32 = np.float32(det_center)
    zeros = np.zeros((out_size, out_size), dtype=np.float32)
    recon = np.zeros((out_size, out_size), dtype=np.float32)

    for a in range(n_ang):
        th = thetas[a]
        ct = np.float32(np.cos(th))
        st = np.float32(np.sin(th))
        inv_U = np.float32(1.0) / (np.float32(1.0) - (X * ct + Y * st) * inv_Dso)
        det_idx = ((-X * st + Y * ct) * inv_U) * inv_dt + dc32
        val = cv2.remap(
            q32[:, a : a + 1],
            zeros,
            det_idx,
            interpolation=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=0.0,
        )
        recon += val * (inv_U * inv_U)

    recon *= np.float32(0.5 * d_theta)
    return recon.astype(np.float64), x_coords, y_coords, pix_mm


def largest_component(mask: np.ndarray) -> np.ndarray:
    lbl, n = label(mask)
    if n == 0:
        raise RuntimeError("No foreground connected component found.")
    sizes = np.bincount(lbl.ravel())
    sizes[0] = 0
    return lbl == int(np.argmax(sizes))


def analyze_specimen_01(recon: np.ndarray, xc: np.ndarray, yc: np.ndarray, pix_mm: float) -> dict:
    X, Y = np.meshgrid(xc, yc)
    rs = gaussian_filter(recon, sigma=0.25 / pix_mm)
    body = largest_component(binary_fill_holes(binary_closing(rs >= 0.012, structure=disk_struct(0.6, pix_mm))))
    body_area = float(body.sum() * pix_mm * pix_mm)
    body_c = [round(float(X[body].mean()), 4), round(float(Y[body].mean()), 4)]
    mat_mask = body & (rs >= 0.018) & (rs <= 0.042)
    mat_mu = float(np.median(recon[mat_mask]))

    inc_raw = (rs >= 0.050) & body
    il0, n0 = label(inc_raw)
    clean_inc = np.zeros_like(inc_raw)
    for k in range(1, n0 + 1):
        m = il0 == k
        if m.sum() * pix_mm * pix_mm >= 1.5:
            clean_inc |= m

    dil = binary_dilation(clean_inc, structure=disk_struct(2.0, pix_mm))
    cl, nc = label(dil)
    clusters = []
    for k in range(1, nc + 1):
        m = clean_inc & (cl == k)
        ar = float(m.sum() * pix_mm * pix_mm)
        if ar >= 2.0:
            clusters.append(
                {
                    "area_mm2": round(ar, 4),
                    "centroid_mm": [round(float(X[m].mean()), 4), round(float(Y[m].mean()), 4)],
                    "median_attenuation_per_mm": round(float(np.median(recon[m])), 6),
                }
            )
    clusters.sort(key=lambda d: -d["area_mm2"])
    mus = [c["median_attenuation_per_mm"] for c in clusters]
    hi_rank = int(np.argmax(mus)) + 1
    lo_rank = int(np.argmin(mus)) + 1
    d12 = float(
        np.hypot(
            clusters[0]["centroid_mm"][0] - clusters[1]["centroid_mm"][0],
            clusters[0]["centroid_mm"][1] - clusters[1]["centroid_mm"][1],
        )
    )
    return {
        "outer_body_area_mm2": round(body_area, 3),
        "outer_body_centroid_mm": body_c,
        "matrix_median_attenuation_per_mm": round(mat_mu, 6),
        "inclusion_cluster_count": len(clusters),
        "inclusion_clusters": clusters,
        "highest_attenuation_cluster_rank": hi_rank,
        "lowest_attenuation_cluster_rank": lo_rank,
        "largest_to_second_centroid_distance_mm": round(d12, 4),
    }


def analyze_specimen_02(recon: np.ndarray, xc: np.ndarray, yc: np.ndarray, pix_mm: float) -> dict:
    X, Y = np.meshgrid(xc, yc)
    rs = gaussian_filter(recon, sigma=0.20 / pix_mm)
    body = largest_component(binary_fill_holes(binary_closing(rs >= 0.012, structure=disk_struct(0.4, pix_mm))))
    body_area = float(body.sum() * pix_mm * pix_mm)
    bx, by = float(X[body].mean()), float(Y[body].mean())

    bnd = body & (~binary_erosion(body, iterations=1))
    rx = X[bnd] - bx
    ry = Y[bnd] - by
    rad = np.hypot(rx, ry)
    ang = np.rad2deg(np.arctan2(ry, rx)) % 360.0

    i1 = int(np.argmax(rad))
    phi1 = ang[i1]
    d1 = np.abs(((ang - phi1 + 180.0) % 360.0) - 180.0)
    m1 = (d1 <= 5.0) & (rad >= np.percentile(rad[d1 <= 5.0], 80))
    t1 = [round(float(X[bnd][m1].mean()), 4), round(float(Y[bnd][m1].mean()), 4)]

    opp = np.abs(((ang - phi1 + 180.0) % 360.0) - 180.0) > 90.0
    i2 = int(np.argmax(np.where(opp, rad, -1.0)))
    phi2 = ang[i2]
    d2 = np.abs(((ang - phi2 + 180.0) % 360.0) - 180.0)
    m2 = (d2 <= 5.0) & (rad >= np.percentile(rad[d2 <= 5.0], 80))
    t2 = [round(float(X[bnd][m2].mean()), 4), round(float(Y[bnd][m2].mean()), 4)]

    tips = sorted([t1, t2], key=lambda p: p[0])
    tip_span = float(np.hypot(tips[1][0] - tips[0][0], tips[1][1] - tips[0][1]))
    tip_axis = float(np.rad2deg(np.arctan2(tips[1][1] - tips[0][1], tips[1][0] - tips[0][0])) % 180.0)

    dist_in = distance_transform_edt(body) * pix_mm
    shell = body & (rs > 0.035)
    lobe_cand = binary_opening(
        body & (dist_in > 3.2) & (rs > 0.015) & (rs < 0.035),
        structure=disk_struct(0.25, pix_mm),
    )
    ll, nl = label(lobe_cand)
    lobes = []
    lobe_union = np.zeros_like(lobe_cand)
    for k in range(1, nl + 1):
        m = ll == k
        ar = float(m.sum() * pix_mm * pix_mm)
        if ar >= 20.0:
            lobe_union |= m
            lobes.append(
                {
                    "area_mm2": round(ar, 4),
                    "centroid_mm": [round(float(X[m].mean()), 4), round(float(Y[m].mean()), 4)],
                    "median_attenuation_per_mm": round(float(np.median(recon[m])), 6),
                }
            )
    lobes.sort(key=lambda d: d["centroid_mm"][0])
    shell_mu = float(np.median(recon[shell]))
    lobe_mu = float(np.median(recon[lobe_union]))
    ratio = shell_mu / lobe_mu
    lobe_dist = float(
        np.hypot(
            lobes[1]["centroid_mm"][0] - lobes[0]["centroid_mm"][0],
            lobes[1]["centroid_mm"][1] - lobes[0]["centroid_mm"][1],
        )
    )
    return {
        "outer_body_area_mm2": round(body_area, 3),
        "outer_body_centroid_mm": [round(bx, 4), round(by, 4)],
        "protrusion_tips_mm": tips,
        "protrusion_span_mm": round(tip_span, 4),
        "protrusion_axis_angle_deg": round(tip_axis, 4),
        "shell_median_attenuation_per_mm": round(shell_mu, 6),
        "interior_lobe_count": len(lobes),
        "interior_lobes": lobes,
        "shell_to_lobe_attenuation_ratio": round(ratio, 4),
        "lobe_centroid_distance_mm": round(lobe_dist, 4),
    }


def analyze_specimen_03(recon: np.ndarray, xc: np.ndarray, yc: np.ndarray, pix_mm: float) -> dict:
    X, Y = np.meshgrid(xc, yc)
    rs = gaussian_filter(recon, sigma=0.25 / pix_mm)
    sol = binary_opening(rs >= 0.022, structure=disk_struct(0.25, pix_mm))
    body = largest_component(binary_fill_holes(sol))
    body_area = float(body.sum() * pix_mm * pix_mm)
    bx, by = float(X[body].mean()), float(Y[body].mean())
    eq_diam = float(2.0 * np.sqrt(body_area / np.pi))
    mat_mu = float(np.median(recon[body & sol]))

    cav = binary_opening(body & (~sol), structure=disk_struct(0.25, pix_mm))
    cl, nc = label(cav)
    cavs = []
    for k in range(1, nc + 1):
        m = cl == k
        ar = float(m.sum() * pix_mm * pix_mm)
        if ar >= 50.0:
            cx, cy = float(X[m].mean()), float(Y[m].mean())
            cov = np.cov(np.vstack([X[m] - cx, Y[m] - cy]))
            _, evecs = np.linalg.eigh(cov)
            ang = float(np.rad2deg(np.arctan2(evecs[1, 1], evecs[0, 1])) % 180.0)
            cavs.append(
                {
                    "area_mm2": round(ar, 4),
                    "centroid_mm": [round(cx, 4), round(cy, 4)],
                    "principal_axis_angle_deg": round(ang, 4),
                }
            )
    cavs.sort(key=lambda d: -d["area_mm2"])
    d12 = float(
        np.hypot(
            cavs[1]["centroid_mm"][0] - cavs[0]["centroid_mm"][0],
            cavs[1]["centroid_mm"][1] - cavs[0]["centroid_mm"][1],
        )
    )
    a12 = float(
        np.rad2deg(
            np.arctan2(
                cavs[1]["centroid_mm"][1] - cavs[0]["centroid_mm"][1],
                cavs[1]["centroid_mm"][0] - cavs[0]["centroid_mm"][0],
            )
        )
    )
    cav_frac = sum(c["area_mm2"] for c in cavs) / body_area
    return {
        "outer_body_area_mm2": round(body_area, 3),
        "outer_body_centroid_mm": [round(bx, 4), round(by, 4)],
        "equivalent_diameter_mm": round(eq_diam, 4),
        "matrix_median_attenuation_per_mm": round(mat_mu, 6),
        "major_cavity_count": len(cavs),
        "major_cavities": cavs,
        "cavity_centroid_distance_mm": round(d12, 4),
        "cavity_vector_angle_deg": round(a12, 4),
        "cavity_area_fraction": round(cav_frac, 5),
    }


def solve(workspace: str, output_path: str, out_size: int = 512, filter_type: str = "shepp-logan") -> dict:
    geom_path = os.path.join(workspace, "geometry.json")
    with open(geom_path, "r", encoding="utf-8") as f:
        geom = json.load(f)

    specs = geom["specimens"]
    analyzers = {
        "specimen_01": analyze_specimen_01,
        "specimen_02": analyze_specimen_02,
        "specimen_03": analyze_specimen_03,
    }
    def _run_one(sid: str) -> tuple[str, dict]:
        sino = load_sinogram(workspace, specs[sid])
        recon, xc, yc, pix_mm = fanbeam_fbp(sino, specs[sid], out_size=out_size, filter_type=filter_type)
        return sid, analyzers[sid](recon, xc, yc, pix_mm)

    results = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for sid, res in pool.map(_run_one, ["specimen_01", "specimen_02", "specimen_03"]):
            results[sid] = res

    payload = {"specimens": results}
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Fan-beam X-ray CT FBP reference solver.")
    parser.add_argument("--workspace", default="/workspace", help="Workspace directory containing sinograms and geometry.json.")
    parser.add_argument("--output", default=None, help="Output JSON path (defaults to <workspace>/answer.json).")
    parser.add_argument("--size", type=int, default=512, help="Reconstruction grid dimension.")
    parser.add_argument("--filter", default="shepp-logan", choices=["ram-lak", "shepp-logan", "hann", "cosine"])
    args = parser.parse_args()
    out_path = args.output or os.path.join(args.workspace, "answer.json")
    solve(args.workspace, out_path, out_size=args.size, filter_type=args.filter)


if __name__ == "__main__":
    main()
