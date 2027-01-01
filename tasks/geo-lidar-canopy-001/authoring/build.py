#!/usr/bin/env python3
"""Build script for `geo-lidar-canopy-001` (Harbor 1.4).

Generates 16 shuffled 240x240 peak-summer USDA NAIP forest-canopy optical discs
and 16 independently shuffled 132x132 bare-earth airborne LiDAR isotropic
Chiba-style Red Relief Image Map (RRIM) sub-ROIs from USGS 3DEP 2 m DTMs and
USDA NAIP 4-band imagery (US Federal Public Domain via Microsoft Planetary Computer).

Geometry/shuffling defaults to OS entropy (`--seed None`), and pixel-level dither
always uses a strictly separate, unseeded OS-entropy generator (`dither_rng`).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import stat
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

TASK_ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST_POOL_PATH = TASK_ROOT / "authoring" / "pool20_manifest.json"
ASSETS_DIR = TASK_ROOT / "environment" / "assets"
OPT_DIR = ASSETS_DIR / "optical"
LIDAR_DIR = ASSETS_DIR / "lidar"
TESTS_DIR = TASK_ROOT / "tests"
SOLUTION_DIR = TASK_ROOT / "solution"
PROVENANCE_PATH = TASK_ROOT / "authoring" / "provenance.json"

OPT_SIZE = 240
OPT_RADIUS = 114.0
LIDAR_SIZE = 132
LIDAR_RADIUS = 61.0
NOMINAL_SRC_PER_OPT = 1.90  # 2.0 m/px native -> 3.80 m/px nominal optical
SCALE_JITTER_LO = 0.92
SCALE_JITTER_HI = 1.08
OFFSET_R_LO = 14.0
OFFSET_R_HI = 34.0
PRE_BLUR_SIGMA = 0.95
POST_PSF_SIGMA_OPT = 0.65
POST_PSF_SIGMA_LIDAR = 0.65
DITHER_STD_OPT = 1.40
DITHER_STD_LIDAR = 1.40
POS_TOL_PX = 18.0
ANG_TOL_DEG = 15.0


def make_isotropic_rrim(z_m: np.ndarray, mpp: float = 2.0) -> np.ndarray:
    """Compute strictly rotation- and reflection-invariant Chiba-style RRIM (float32 0..255)."""
    zs = gaussian_filter(z_m.astype(np.float64), sigma=1.2)
    gy, gx = np.gradient(zs, mpp)
    slope_deg = np.degrees(np.arctan(np.hypot(gx, gy)))
    tpi = 0.55 * (zs - gaussian_filter(zs, sigma=18.0)) + 0.45 * (
        zs - gaussian_filter(zs, sigma=45.0)
    )
    s_norm = np.clip(slope_deg / 36.0, 0.0, 1.0)
    t_scale = max(float(np.percentile(np.abs(tpi), 96)), 8.0)
    t_norm = np.clip(0.5 + 0.48 * (tpi / t_scale), 0.0, 1.0)
    base = 0.14 + 0.80 * t_norm
    r = np.clip(base * (1.0 - 0.18 * s_norm) + 0.45 * s_norm * (0.55 + 0.45 * t_norm), 0.0, 1.0)
    g = np.clip(base * (1.0 - 0.82 * s_norm), 0.0, 1.0)
    b = np.clip(base * (1.0 - 0.86 * s_norm), 0.0, 1.0)
    return (np.stack([r, g, b], axis=-1) * 255.0).astype(np.float32)


def fetch_sites_online(sites: List[Dict[str, Any]]) -> Tuple[np.ndarray, np.ndarray]:
    """Download exact 600x600 UTM 2 m DTM & NAIP RGB arrays directly from Planetary Computer STAC."""
    import planetary_computer as pc
    import rasterio
    import requests
    from rasterio.enums import Resampling
    from rasterio.vrt import WarpedVRT

    os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
    os.environ.setdefault("GDAL_HTTP_MULTIRANGE", "YES")
    os.environ.setdefault("GDAL_HTTP_MERGE_CONSECUTIVE_RANGES", "YES")

    stac_base = "https://planetarycomputer.microsoft.com/api/stac/v1/collections"
    dtms, rgbs = [], []
    for s in sites:
        dtm_item = requests.get(
            f"{stac_base}/3dep-lidar-dtm/items/{s['dtm_id']}", timeout=30
        ).json()
        naip_item = requests.get(
            f"{stac_base}/naip/items/{s['naip_id']}", timeout=30
        ).json()
        dtm_href = pc.sign(dtm_item["assets"]["data"]["href"])
        naip_href = pc.sign(naip_item["assets"]["image"]["href"])
        e, n = float(s["utm_e"]), float(s["utm_n"])
        epsg = str(s["epsg"])
        bounds = (e - 600.0, n - 600.0, e + 600.0, n + 600.0)
        dst_transform = rasterio.transform.from_bounds(*bounds, 600, 600)
        with rasterio.open(dtm_href) as src:
            with WarpedVRT(
                src, crs=epsg, transform=dst_transform, width=600, height=600, resampling=Resampling.bilinear
            ) as vrt:
                z = vrt.read(1).astype(np.float32)
        with rasterio.open(naip_href, overview_level=1) as src:
            with WarpedVRT(
                src, crs=epsg, transform=dst_transform, width=600, height=600, resampling=Resampling.bilinear
            ) as vrt:
                arr = vrt.read([1, 2, 3])
        dtms.append(z)
        rgbs.append(np.transpose(arr, (1, 2, 0)).astype(np.uint8))
    return np.stack(dtms, axis=0), np.stack(rgbs, axis=0)


def save_clean_png(arr_rgb: np.ndarray, out_path: pathlib.Path) -> str:
    """Save metadata-stripped RGB PNG and return its SHA-256 hex digest."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.fromarray(arr_rgb, mode="RGB")
    img.save(out_path, format="PNG", optimize=True)
    return hashlib.sha256(out_path.read_bytes()).hexdigest()


def build_task(
    raw_npz: pathlib.Path | None,
    fetch_online: bool,
    seed: int | None,
    qa_sheet: pathlib.Path | None,
) -> None:
    pool = json.loads(MANIFEST_POOL_PATH.read_text(encoding="utf-8"))
    selected_sites = [s for s in pool if s.get("default_selected", False)]
    if len(selected_sites) != 16:
        raise RuntimeError(f"Expected 16 default_selected sites, got {len(selected_sites)}")

    if fetch_online:
        dtms_sel, rgbs_sel = fetch_sites_online(selected_sites)
    else:
        if raw_npz is None or not raw_npz.exists():
            raise FileNotFoundError(
                "Provide --raw-npz <cached_pool.npz> or pass --fetch-online to download from Planetary Computer."
            )
        nz = np.load(raw_npz)
        idxs = [int(s["raw_index"]) for s in selected_sites]
        dtms_sel = nz["dtm"][idxs]
        rgbs_sel = nz["rgb"][idxs]

    # Geometry/shuffling RNG (defaults to unseeded OS entropy when seed is None)
    rng = np.random.default_rng(seed)
    # Strictly separate, ALWAYS unseeded OS-entropy RNG for pixel-level dither noise
    dither_rng = np.random.default_rng()

    n = len(selected_sites)
    opt_perm = rng.permutation(n)
    lidar_perm = rng.permutation(n)
    flip_flags = np.array([False] * (n // 2) + [True] * (n - n // 2), dtype=bool)
    rng.shuffle(flip_flags)

    yy_o, xx_o = np.mgrid[0:OPT_SIZE, 0:OPT_SIZE]
    rr_o = np.hypot(xx_o - OPT_SIZE / 2.0, yy_o - OPT_SIZE / 2.0)
    alpha_o = np.clip((OPT_RADIUS + 0.5 - rr_o) / 1.5, 0.0, 1.0)[..., None].astype(np.float32)

    yy_l, xx_l = np.mgrid[0:LIDAR_SIZE, 0:LIDAR_SIZE]
    rr_l = np.hypot(xx_l - LIDAR_SIZE / 2.0, yy_l - LIDAR_SIZE / 2.0)
    alpha_l = np.clip((LIDAR_RADIUS + 0.5 - rr_l) / 1.5, 0.0, 1.0)[..., None].astype(np.float32)

    # Clear old assets
    OPT_DIR.mkdir(parents=True, exist_ok=True)
    LIDAR_DIR.mkdir(parents=True, exist_ok=True)
    for old in list(OPT_DIR.glob("*.png")) + list(LIDAR_DIR.glob("*.png")):
        old.unlink()

    # Map site_k -> optical_id, lidar_id
    site_to_opt_idx = {int(site_k): int(pos) for pos, site_k in enumerate(opt_perm)}
    site_to_lid_idx = {int(site_k): int(pos) for pos, site_k in enumerate(lidar_perm)}

    opt_imgs_by_id: Dict[str, np.ndarray] = {}
    lid_imgs_by_id: Dict[str, np.ndarray] = {}
    gt_alignments: Dict[str, Dict[str, Any]] = {}
    site_records: List[Dict[str, Any]] = []
    file_hashes: Dict[str, str] = {}

    for site_k in range(n):
        opt_pos = site_to_opt_idx[site_k]
        lid_pos = site_to_lid_idx[site_k]
        opt_id = f"opt_{opt_pos + 1:02d}"
        lid_id = f"lidar_{lid_pos + 1:02d}"

        rgb600 = gaussian_filter(rgbs_sel[site_k].astype(np.float32), sigma=(PRE_BLUR_SIGMA, PRE_BLUR_SIGMA, 0.0))
        rrim600 = gaussian_filter(
            make_isotropic_rrim(dtms_sel[site_k], mpp=2.0),
            sigma=(PRE_BLUR_SIGMA, PRE_BLUR_SIGMA, 0.0),
        )

        # Optical disc random azimuth & scale jitter
        scene_ang = float(rng.uniform(0.0, 360.0))
        opt_scale_jit = float(rng.uniform(SCALE_JITTER_LO, SCALE_JITTER_HI))
        s_opt = NOMINAL_SRC_PER_OPT * opt_scale_jit
        th = math.radians(scene_ang)
        co, so = math.cos(th), math.sin(th)

        dx_o = (xx_o - OPT_SIZE / 2.0).astype(np.float32)
        dy_o = (yy_o - OPT_SIZE / 2.0).astype(np.float32)
        mx_o = (300.0 + s_opt * (co * dx_o + so * dy_o)).astype(np.float32)
        my_o = (300.0 + s_opt * (-so * dx_o + co * dy_o)).astype(np.float32)
        opt_f = cv2.remap(rgb600, mx_o, my_o, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        opt_f = gaussian_filter(opt_f, sigma=(POST_PSF_SIGMA_OPT, POST_PSF_SIGMA_OPT, 0.0))
        opt_f = opt_f + dither_rng.normal(0.0, DITHER_STD_OPT, size=opt_f.shape).astype(np.float32)
        opt_u8 = np.clip(np.rint(opt_f * alpha_o), 0, 255).astype(np.uint8)

        # LiDAR sub-ROI 5-DoF transform (Flip-First-Then-CW-Rotate) sampled in a single hop from native 600x600
        r_off = float(rng.uniform(OFFSET_R_LO, OFFSET_R_HI))
        a_off = float(rng.uniform(0.0, 2.0 * math.pi))
        cx = OPT_SIZE / 2.0 + r_off * math.cos(a_off)
        cy = OPT_SIZE / 2.0 + r_off * math.sin(a_off)
        flip = bool(flip_flags[site_k])
        ang_deg = float(rng.uniform(0.0, 360.0))
        rel_scale = float(rng.uniform(SCALE_JITTER_LO, SCALE_JITTER_HI))

        rad = math.radians(ang_deg)
        ca, sa = math.cos(rad), math.sin(rad)
        du = (xx_l - LIDAR_SIZE / 2.0).astype(np.float32)
        dv = (yy_l - LIDAR_SIZE / 2.0).astype(np.float32)
        u1 = -du if flip else du
        xo_l = cx + rel_scale * (ca * u1 - sa * dv)
        yo_l = cy + rel_scale * (sa * u1 + ca * dv)

        dx_l = xo_l - OPT_SIZE / 2.0
        dy_l = yo_l - OPT_SIZE / 2.0
        mx_l = (300.0 + s_opt * (co * dx_l + so * dy_l)).astype(np.float32)
        my_l = (300.0 + s_opt * (-so * dx_l + co * dy_l)).astype(np.float32)
        lid_f = cv2.remap(rrim600, mx_l, my_l, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        lid_f = gaussian_filter(lid_f, sigma=(POST_PSF_SIGMA_LIDAR, POST_PSF_SIGMA_LIDAR, 0.0))
        lid_f = lid_f + dither_rng.normal(0.0, DITHER_STD_LIDAR, size=lid_f.shape).astype(np.float32)
        lid_u8 = np.clip(np.rint(lid_f * alpha_l), 0, 255).astype(np.uint8)

        opt_path = OPT_DIR / f"{opt_id}.png"
        lid_path = LIDAR_DIR / f"{lid_id}.png"
        file_hashes[f"optical/{opt_id}.png"] = save_clean_png(opt_u8, opt_path)
        file_hashes[f"lidar/{lid_id}.png"] = save_clean_png(lid_u8, lid_path)
        opt_imgs_by_id[opt_id] = opt_u8
        lid_imgs_by_id[lid_id] = lid_u8

        gt_alignments[lid_id] = {
            "optical_id": opt_id,
            "center": [round(cx, 2), round(cy, 2)],
            "flip": flip,
            "angle_deg": round(ang_deg, 2),
            "rel_scale_nuisance": round(rel_scale, 4),
            "scene_azimuth_deg": round(scene_ang, 2),
            "site_pool_id": int(selected_sites[site_k]["pool_id"]),
        }
        site_records.append(
            {
                "pool_id": int(selected_sites[site_k]["pool_id"]),
                "dtm_id": selected_sites[site_k]["dtm_id"],
                "naip_id": selected_sites[site_k]["naip_id"],
                "naip_date": selected_sites[site_k]["naip_date"],
                "relief_m": selected_sites[site_k]["relief_m"],
                "mean_slope_deg": selected_sites[site_k]["mean_slope_deg"],
                "veg_frac": selected_sites[site_k]["veg_frac"],
            }
        )

    gt_alignments = {k: gt_alignments[k] for k in sorted(gt_alignments.keys())}
    valid_opt_ids = [f"opt_{i:02d}" for i in range(1, n + 1)]
    valid_lid_ids = [f"lidar_{i:02d}" for i in range(1, n + 1)]

    # 1. Workspace manifest.json (strictly zero ground truth!)
    ws_manifest = {
        "task_id": "geo-lidar-canopy-001",
        "optical_discs": [f"optical/{oid}.png" for oid in valid_opt_ids],
        "lidar_subrois": [f"lidar/{lid}.png" for lid in valid_lid_ids],
        "optical_size_px": OPT_SIZE,
        "optical_radius_px": int(OPT_RADIUS),
        "lidar_size_px": LIDAR_SIZE,
        "lidar_radius_px": int(LIDAR_RADIUS),
        "nominal_optical_gsd_m_per_px": 3.8,
        "scale_jitter_range": [SCALE_JITTER_LO, SCALE_JITTER_HI],
        "convention": "flip_horizontal_first_then_rotate_clockwise",
    }
    (ASSETS_DIR / "manifest.json").write_text(json.dumps(ws_manifest, indent=2) + "\n", encoding="utf-8")

    # 2. tests/ground_truth.json
    TESTS_DIR.mkdir(parents=True, exist_ok=True)
    gt_payload = {
        "task_id": "geo-lidar-canopy-001",
        "optical_size_px": OPT_SIZE,
        "lidar_size_px": LIDAR_SIZE,
        "pos_tolerance_px": POS_TOL_PX,
        "angle_tolerance_deg": ANG_TOL_DEG,
        "valid_optical_ids": valid_opt_ids,
        "alignments": gt_alignments,
    }
    (TESTS_DIR / "ground_truth.json").write_text(json.dumps(gt_payload, indent=2) + "\n", encoding="utf-8")

    # 3. solution/solve.sh (oracle solution)
    SOLUTION_DIR.mkdir(parents=True, exist_ok=True)
    oracle_answer = {
        "alignments": {
            lid: {
                "optical_id": e["optical_id"],
                "center": e["center"],
                "flip": e["flip"],
                "angle_deg": e["angle_deg"],
            }
            for lid, e in gt_alignments.items()
        }
    }
    solve_sh = SOLUTION_DIR / "solve.sh"
    solve_sh.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        "workspace=\"${VLE_WORKSPACE_DIR:-/workspace}\"\n"
        "cat <<'JSON' > \"$workspace/answer.json\"\n"
        + json.dumps(oracle_answer, indent=2)
        + "\nJSON\n",
        encoding="utf-8",
    )
    os.chmod(solve_sh, os.stat(solve_sh).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    # 4. authoring/provenance.json (non-secret provenance & aggregate stats; NO seed!)
    total_png_bytes = sum(p.stat().st_size for p in list(OPT_DIR.glob("*.png")) + list(LIDAR_DIR.glob("*.png")))
    prov = {
        "task_id": "geo-lidar-canopy-001",
        "sources": {
            "lidar_dtm": {
                "collection": "3dep-lidar-dtm",
                "provider": "USGS via Microsoft Planetary Computer STAC",
                "license": "Public Domain (US Federal Government Work)",
            },
            "optical_aerial": {
                "collection": "naip",
                "provider": "USDA FPAC-BC via Microsoft Planetary Computer STAC",
                "acquisition_date": "2022-06-25",
                "license": "Public Domain (US Federal Government Work)",
            },
        },
        "rng_policy": {
            "geometry_and_shuffle": "os_entropy_unseeded_default",
            "pixel_dither": "separate_unseeded_os_entropy",
        },
        "optics": {
            "optical_size_px": OPT_SIZE,
            "optical_radius_px": int(OPT_RADIUS),
            "lidar_size_px": LIDAR_SIZE,
            "lidar_radius_px": int(LIDAR_RADIUS),
            "pre_blur_sigma": PRE_BLUR_SIGMA,
            "post_psf_sigma_opt": POST_PSF_SIGMA_OPT,
            "post_psf_sigma_lidar": POST_PSF_SIGMA_LIDAR,
            "dither_std_opt": DITHER_STD_OPT,
            "dither_std_lidar": DITHER_STD_LIDAR,
            "rrim_mode": "isotropic_chiba_tpi_slope_no_hillshade",
        },
        "summary": {
            "num_sites": n,
            "flip_true_count": sum(1 for e in gt_alignments.values() if e["flip"]),
            "flip_false_count": sum(1 for e in gt_alignments.values() if not e["flip"]),
            "total_png_bytes": total_png_bytes,
            "naip_dates": sorted({r["naip_date"] for r in site_records}),
        },
        "selected_sites": site_records,
        "asset_sha256": {k: file_hashes[k] for k in sorted(file_hashes.keys())},
    }
    PROVENANCE_PATH.write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")

    # 5. Optional QA visual verification sheet (written OUTSIDE repository when requested)
    if qa_sheet is not None:
        cols = 2
        rows = (n + 1) // 2
        cell = 240
        pad = 8
        canvas = np.full((rows * (cell + pad), cols * (cell * 3 + 2 * pad), 3), 25, dtype=np.uint8)
        for idx, lid in enumerate(valid_lid_ids):
            e = gt_alignments[lid]
            opt_im = opt_imgs_by_id[e["optical_id"]]
            lid_im = lid_imgs_by_id[lid]
            # Pad lid_im into 240x240 display tile
            lid_disp = np.zeros((cell, cell, 3), dtype=np.uint8)
            o0 = (cell - LIDAR_SIZE) // 2
            lid_disp[o0 : o0 + LIDAR_SIZE, o0 : o0 + LIDAR_SIZE] = lid_im
            # Forward-warp lidar_im onto optical disc using exact instruction.md formula!
            cx, cy = float(e["center"][0]), float(e["center"][1])
            fl = bool(e["flip"])
            ang = float(e["angle_deg"])
            sc = float(e["rel_scale_nuisance"])
            rad = math.radians(ang)
            ca, sa = math.cos(rad), math.sin(rad)
            # Invert forward formula to pull pixels into opt frame:
            # dx = x_o - cx, dy = y_o - cy
            # u' = (ca*dx + sa*dy)/sc, v = (-sa*dx + ca*dy)/sc
            # u = -u' if fl else u'
            dx = (xx_o - cx).astype(np.float32)
            dy = (yy_o - cy).astype(np.float32)
            u_p = (ca * dx + sa * dy) / sc
            v_p = (-sa * dx + ca * dy) / sc
            u_l = (-u_p if fl else u_p) + LIDAR_SIZE / 2.0
            v_l = v_p + LIDAR_SIZE / 2.0
            warped = cv2.remap(lid_im, u_l, v_l, interpolation=cv2.INTER_LINEAR, borderValue=(0, 0, 0))
            in_sub = ((u_l - LIDAR_SIZE / 2.0) ** 2 + (v_l - LIDAR_SIZE / 2.0) ** 2) <= (LIDAR_RADIUS - 1.0) ** 2
            overlay = opt_im.copy()
            overlay[in_sub] = np.clip(
                0.50 * opt_im[in_sub].astype(np.float32) + 0.50 * warped[in_sub].astype(np.float32),
                0,
                255,
            ).astype(np.uint8)
            cv2.circle(overlay, (int(round(cx)), int(round(cy))), int(round(LIDAR_RADIUS * sc)), (255, 255, 0), 1, cv2.LINE_AA)
            cv2.drawMarker(overlay, (int(round(cx)), int(round(cy))), (0, 255, 255), cv2.MARKER_CROSS, 10, 1)

            r_i, c_i = divmod(idx, cols)
            x0 = c_i * (cell * 3 + 2 * pad)
            y0 = r_i * (cell + pad)
            canvas[y0 : y0 + cell, x0 : x0 + cell] = opt_im
            canvas[y0 : y0 + cell, x0 + cell : x0 + 2 * cell] = lid_disp
            canvas[y0 : y0 + cell, x0 + 2 * cell : x0 + 3 * cell] = overlay
            txt = f"{lid}->{e['optical_id']} ({cx:.0f},{cy:.0f}) fl={int(fl)} a={ang:.0f} s={sc:.2f}"
            cv2.putText(canvas, txt, (x0 + 4, y0 + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 0), 1, cv2.LINE_AA)

        qa_sheet.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(qa_sheet), cv2.cvtColor(canvas, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 92])

    print(
        f"Built geo-lidar-canopy-001: 32 PNGs ({total_png_bytes / 1024:.1f} KiB), "
        f"flips={prov['summary']['flip_true_count']}/{prov['summary']['flip_false_count']}, "
        f"dates={prov['summary']['naip_dates']}"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Build geo-lidar-canopy-001 assets and GT.")
    ap.add_argument("--raw-npz", type=pathlib.Path, default=None, help="Optional local NPZ cache of 600x600 DTM/RGB arrays")
    ap.add_argument("--fetch-online", action="store_true", help="Fetch raw 600x600 DTM & NAIP tiles directly from Planetary Computer STAC")
    ap.add_argument("--seed", type=int, default=None, help="Optional geometry seed for debugging (default None uses fresh OS entropy; dither is always unseeded)")
    ap.add_argument("--qa-sheet", type=pathlib.Path, default=None, help="Optional path outside repo to save 16-pair visual alignment verification sheet")
    args = ap.parse_args()
    build_task(args.raw_npz, args.fetch_online, args.seed, args.qa_sheet)


if __name__ == "__main__":
    main()
