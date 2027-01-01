#!/usr/bin/env python3
"""Reproducible builder for `phys-mars-thermal-001`.

Builds 16 shuffled circular 240x240 NASA MRO CTX afternoon daylight optical
discs and 16 independently shuffled circular 104x104 NASA Mars Odyssey THEMIS
pre-dawn (~4 AM) Band-9 (12.57 um) nighttime thermal-infrared sub-ROIs
(perceptually uniform `inferno` colormap) from public USGS Astrogeology S3
GeoTIFFs (U.S. Public Domain).

Anti-seed-leakage design:
- Geometry & shuffling default to fresh OS entropy (`--seed None`).
- Pixel dither ALWAYS uses a strictly separate unseeded OS-entropy RNG
  (`dither_rng = np.random.default_rng()`), never coupled to `--seed`.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Tuple

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

TASK_ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST_POOL = pathlib.Path(__file__).resolve().parent / "pool20_manifest.json"

CTX_SIZE = 240
CTX_RADIUS = 114
NIR_SIZE = 104
NIR_RADIUS = 48
PRE_BLUR_SIGMA = 0.85
PRE_BLUR_SIGMA_NIR = 2.40
POST_PSF_SIGMA = 0.65
DITHER_STD = 1.40
POS_TOL_PX = 18.0
ANG_TOL_DEG = 15.0


def fetch_pool_online(pool_cfg: Dict[str, Any]) -> Dict[str, np.ndarray]:
    """Fetch 480x480 co-registered Martian terrain windows directly from public USGS S3."""
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.windows import from_bounds

    os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"
    os.environ["CPL_VSIL_CURL_ALLOWED_EXTENSIONS"] = ".tif,.tiff"

    bucket = pool_cfg["source_bucket"].rstrip("/")
    fetch_sz = int(pool_cfg["fetch_size_px"])
    sites = pool_cfg["sites"]
    n = len(sites)

    CTX = np.zeros((n, fetch_sz, fetch_sz), dtype=np.uint8)
    NIR = np.zeros((n, fetch_sz, fetch_sz), dtype=np.uint8)

    by_quad: Dict[str, List[int]] = {}
    for idx, s in enumerate(sites):
        by_quad.setdefault(s["quad"], []).append(idx)

    def fetch_quad(idxs: List[int]) -> List[Tuple[int, np.ndarray, np.ndarray]]:
        s0 = sites[idxs[0]]
        c_url = f"/vsicurl/{bucket}/{s0['ctx_key']}"
        n_url = f"/vsicurl/{bucket}/{s0['nir_key']}"
        out = []
        with rasterio.open(c_url) as sc, rasterio.open(n_url) as sn:
            for i in idxs:
                s = sites[i]
                x0, y0, half = float(s["x0_m"]), float(s["y0_m"]), float(s["half_m"])
                wb = (x0 - half, y0 - half, x0 + half, y0 + half)
                c_raw = sc.read(1, window=from_bounds(*wb, sc.transform), out_shape=(fetch_sz, fetch_sz), resampling=Resampling.cubic).astype(np.float32)
                n_raw = sn.read(1, window=from_bounds(*wb, sn.transform), out_shape=(fetch_sz, fetch_sz), resampling=Resampling.cubic).astype(np.float32)
                assert not (c_raw <= -32000).any(), f"Unexpected CTX nodata in pool_id={s['pool_id']}"
                assert not (n_raw <= 0).any(), f"Unexpected NIR nodata in pool_id={s['pool_id']}"
                c_lo, c_hi = np.percentile(c_raw, [1.5, 98.5])
                n_lo, n_hi = np.percentile(n_raw, [1.5, 98.5])
                c_u8 = np.clip((c_raw - c_lo) / max(c_hi - c_lo, 1.0) * 255.0, 0, 255).astype(np.uint8)
                n_u8 = np.clip((n_raw - n_lo) / max(n_hi - n_lo, 1.0) * 255.0, 0, 255).astype(np.uint8)
                out.append((i, c_u8, n_u8))
        return out

    with ThreadPoolExecutor(max_workers=5) as ex:
        for res in ex.map(fetch_quad, by_quad.values()):
            for i, c_u8, n_u8 in res:
                CTX[i] = c_u8
                NIR[i] = n_u8
    return {"CTX": CTX, "NIR": NIR}


def equalize_scalar_disc(img: np.ndarray, mask: np.ndarray, target_mean: float = 128.0, target_std: float = 52.0) -> np.ndarray:
    """Equalize interior mean & std across discs to eliminate global brightness/contrast shortcuts."""
    vals = img[mask]
    m = float(vals.mean())
    s = max(float(vals.std()), 1.0)
    out = (img - m) * (target_std / s) + target_mean
    return np.clip(out, 0.0, 255.0).astype(np.float32)


def save_stripped_png(rgb_u8: np.ndarray, path: pathlib.Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgb_u8, mode="RGB").save(path, format="PNG", compress_level=6, optimize=False)
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_task(raw: Dict[str, np.ndarray], pool_cfg: Dict[str, Any], seed: int | None) -> None:
    geom_rng = np.random.default_rng(seed) if seed is not None else np.random.default_rng()
    # Strictly separate, ALWAYS unseeded OS-entropy RNG for pixel dither
    dither_rng = np.random.default_rng()

    sites = pool_cfg["sites"]
    sel_idxs = [i for i, s in enumerate(sites) if s.get("default_selected")]
    assert len(sel_idxs) == 16, f"Expected 16 default sites, got {len(sel_idxs)}"

    CTX_sel = raw["CTX"][sel_idxs].astype(np.float32)
    NIR_sel = raw["NIR"][sel_idxs].astype(np.float32)
    meta_sel = [sites[i] for i in sel_idxs]

    n = 16
    ctx_perm = geom_rng.permutation(n)   # ctx_{k+1} comes from site ctx_perm[k]
    nir_perm = geom_rng.permutation(n)   # nir_{i+1} comes from site nir_perm[i]
    site_to_ctx_id = {int(site_i): f"ctx_{k + 1:02d}" for k, site_i in enumerate(ctx_perm)}
    flips = np.array([True] * (n // 2) + [False] * (n // 2), dtype=bool)
    geom_rng.shuffle(flips)

    assets_dir = TASK_ROOT / "environment" / "assets"
    ctx_dir = assets_dir / "ctx"
    nir_dir = assets_dir / "nir"
    ctx_dir.mkdir(parents=True, exist_ok=True)
    nir_dir.mkdir(parents=True, exist_ok=True)

    yc, xc = np.mgrid[0:CTX_SIZE, 0:CTX_SIZE].astype(np.float32)
    ctx_mask = ((xc - CTX_SIZE / 2.0) ** 2 + (yc - CTX_SIZE / 2.0) ** 2) <= (CTX_RADIUS ** 2)
    yn, xn = np.mgrid[0:NIR_SIZE, 0:NIR_SIZE].astype(np.float32)
    nir_mask = ((xn - NIR_SIZE / 2.0) ** 2 + (yn - NIR_SIZE / 2.0) ** 2) <= (NIR_RADIUS ** 2)

    src_sz = float(CTX_sel.shape[1])  # 480.0
    src_c = src_sz / 2.0
    base_scale = CTX_SIZE / src_sz    # 0.50

    site_ctx_params: Dict[int, Tuple[float, float]] = {}
    asset_sha256: Dict[str, str] = {}

    for k, site_i in enumerate(ctx_perm):
        site_i = int(site_i)
        ctx_id = f"ctx_{k + 1:02d}"
        sc_ang = float(geom_rng.uniform(0.0, 360.0))
        sc_jit = float(geom_rng.uniform(0.92, 1.08))
        site_ctx_params[site_i] = (sc_ang, sc_jit)

        th = np.deg2rad(sc_ang)
        c, s = float(np.cos(th)), float(np.sin(th))
        inv_s = 1.0 / (base_scale * sc_jit)
        dx = (xc - CTX_SIZE / 2.0) * inv_s
        dy = (yc - CTX_SIZE / 2.0) * inv_s
        sx = (src_c + c * dx + s * dy).astype(np.float32)
        sy = (src_c - s * dx + c * dy).astype(np.float32)

        ctx_pre = gaussian_filter(CTX_sel[site_i], sigma=PRE_BLUR_SIGMA, mode="reflect")
        ctx_warped = cv2.remap(ctx_pre, sx, sy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        ctx_psf = gaussian_filter(ctx_warped, sigma=POST_PSF_SIGMA, mode="reflect")
        ctx_eq = equalize_scalar_disc(ctx_psf, ctx_mask, target_mean=128.0, target_std=52.0)
        ctx_noisy = ctx_eq + dither_rng.normal(0.0, DITHER_STD, size=ctx_eq.shape).astype(np.float32)
        ctx_u8 = np.clip(np.rint(ctx_noisy), 0, 255).astype(np.uint8)
        ctx_rgb = np.stack([ctx_u8, ctx_u8, ctx_u8], axis=-1)
        ctx_rgb[~ctx_mask] = 0

        rel = f"ctx/{ctx_id}.png"
        asset_sha256[rel] = save_stripped_png(ctx_rgb, assets_dir / rel)

    gt_alignments: Dict[str, Dict[str, Any]] = {}
    solve_alignments: Dict[str, Dict[str, Any]] = {}

    for i, site_i in enumerate(nir_perm):
        site_i = int(site_i)
        nir_id = f"nir_{i + 1:02d}"
        ctx_id = site_to_ctx_id[site_i]
        sc_ang, sc_jit = site_ctx_params[site_i]
        flip = bool(flips[i])
        nir_pre = gaussian_filter(NIR_sel[site_i], sigma=PRE_BLUR_SIGMA_NIR, mode="reflect")

        # Draw off-center placement strictly inside CTX disc; ensure rich thermal landmark relief inside sub-ROI
        best_tuple = None
        for _attempt in range(24):
            r_off = float(geom_rng.uniform(18.0, 46.0))
            phi = float(geom_rng.uniform(0.0, 2.0 * np.pi))
            cx = CTX_SIZE / 2.0 + r_off * float(np.cos(phi))
            cy = CTX_SIZE / 2.0 + r_off * float(np.sin(phi))
            ang_deg = float(geom_rng.uniform(0.0, 360.0))
            s_rel = float(geom_rng.uniform(0.90, 1.10))

            u = xn - NIR_SIZE / 2.0
            v = yn - NIR_SIZE / 2.0
            u_p = -u if flip else u
            tm = np.deg2rad(ang_deg)
            cm, sm_ = float(np.cos(tm)), float(np.sin(tm))
            ox = cx + s_rel * (cm * u_p - sm_ * v)
            oy = cy + s_rel * (sm_ * u_p + cm * v)

            th = np.deg2rad(sc_ang)
            ch, sh = float(np.cos(th)), float(np.sin(th))
            inv_s = 1.0 / (base_scale * sc_jit)
            dx = (ox - CTX_SIZE / 2.0) * inv_s
            dy = (oy - CTX_SIZE / 2.0) * inv_s
            sx = (src_c + ch * dx + sh * dy).astype(np.float32)
            sy = (src_c - sh * dx + ch * dy).astype(np.float32)

            nir_warped = cv2.remap(nir_pre, sx, sy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
            nir_psf = gaussian_filter(nir_warped, sigma=POST_PSF_SIGMA, mode="reflect")
            std_val = float(nir_psf[nir_mask].std())
            if best_tuple is None or std_val > best_tuple[0]:
                best_tuple = (std_val, cx, cy, ang_deg, s_rel, nir_psf)
            if std_val >= 34.0:
                break

        _, cx, cy, ang_deg, s_rel, nir_psf = best_tuple
        nir_eq = equalize_scalar_disc(nir_psf, nir_mask, target_mean=124.0, target_std=54.0)
        nir_noisy = nir_eq + dither_rng.normal(0.0, DITHER_STD, size=nir_eq.shape).astype(np.float32)
        nir_u8 = np.clip(np.rint(nir_noisy), 0, 255).astype(np.uint8)
        nir_rgb = cv2.cvtColor(cv2.applyColorMap(nir_u8, cv2.COLORMAP_INFERNO), cv2.COLOR_BGR2RGB)
        nir_rgb[~nir_mask] = 0

        rel = f"nir/{nir_id}.png"
        asset_sha256[rel] = save_stripped_png(nir_rgb, assets_dir / rel)

        gt_alignments[nir_id] = {
            "ctx_id": ctx_id,
            "center": [round(cx, 2), round(cy, 2)],
            "flip": flip,
            "angle_deg": round(ang_deg, 2),
            "rel_scale": round(s_rel, 4),
            "ctx_disc_angle_deg": round(sc_ang, 2),
            "pool_id": int(meta_sel[site_i]["pool_id"]),
            "quad": meta_sel[site_i]["quad"],
        }
        solve_alignments[nir_id] = {
            "ctx_id": ctx_id,
            "center": [round(cx, 2), round(cy, 2)],
            "flip": flip,
            "angle_deg": round(ang_deg, 2),
        }

    # Write manifest.json (ZERO GT, ZERO quadrangle IDs, ZERO timestamps)
    manifest = {
        "task_id": "phys-mars-thermal-001",
        "ctx_discs": [f"ctx/ctx_{i:02d}.png" for i in range(1, n + 1)],
        "nir_subrois": [f"nir/nir_{i:02d}.png" for i in range(1, n + 1)],
        "ctx_size_px": CTX_SIZE,
        "ctx_radius_px": CTX_RADIUS,
        "nir_size_px": NIR_SIZE,
        "nir_radius_px": NIR_RADIUS,
        "ctx_modality": "NASA MRO CTX afternoon daylight visible-wavelength reflectance (grayscale)",
        "nir_modality": "NASA Mars Odyssey THEMIS Band-9 (12.57 um) pre-dawn ~4 AM nighttime thermal IR (inferno colormap)",
        "scale_jitter_range": [0.90, 1.10],
        "convention": "flip_horizontal_first_then_rotate_clockwise",
    }
    (assets_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    gt_payload = {
        "task_id": "phys-mars-thermal-001",
        "ctx_size_px": CTX_SIZE,
        "nir_size_px": NIR_SIZE,
        "pos_tolerance_px": POS_TOL_PX,
        "angle_tolerance_deg": ANG_TOL_DEG,
        "valid_ctx_ids": [f"ctx_{i:02d}" for i in range(1, n + 1)],
        "alignments": gt_alignments,
    }
    gt_path = TASK_ROOT / "tests" / "ground_truth.json"
    gt_path.parent.mkdir(parents=True, exist_ok=True)
    gt_path.write_text(json.dumps(gt_payload, indent=2) + "\n", encoding="utf-8")

    solve_path = TASK_ROOT / "solution" / "solve.sh"
    solve_path.parent.mkdir(parents=True, exist_ok=True)
    solve_json = json.dumps({"alignments": solve_alignments}, indent=2)
    solve_path.write_text(
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'workspace="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'cat <<\'JSON\' > "$workspace/answer.json"\n'
        f"{solve_json}\n"
        "JSON\n",
        encoding="utf-8",
    )
    os.chmod(solve_path, 0o755)
    os.chmod(TASK_ROOT / "tests" / "test.sh", 0o755)
    os.chmod(TASK_ROOT / "tests" / "evaluate.py", 0o755)

    total_bytes = sum((assets_dir / rel).stat().st_size for rel in asset_sha256)
    prov = {
        "task_id": "phys-mars-thermal-001",
        "source": {
            "ctx_dataset": "NASA MRO CTX Controlled Equatorial Mosaics (Robbins et al. 2023, 6 m/px)",
            "nir_dataset": "NASA Mars Odyssey THEMIS Controlled Nighttime Thermal IR Mosaics (Band 9, 12.57 um, 100 m/px)",
            "bucket": "s3://asc-pds-services/mosaic/Mars/",
            "crs": "Equirectangular Mars (R=3396190m, central_meridian=180E)",
            "license": "Public Domain",
        },
        "rng_policy": {
            "geometry_and_shuffle": "os_entropy_unseeded_default",
            "pixel_dither": "separate_unseeded_os_entropy",
        },
        "optics": {
            "ctx_size_px": CTX_SIZE,
            "ctx_radius_px": CTX_RADIUS,
            "nir_size_px": NIR_SIZE,
            "nir_radius_px": NIR_RADIUS,
            "pre_blur_sigma": PRE_BLUR_SIGMA,
            "pre_blur_sigma_nir": PRE_BLUR_SIGMA_NIR,
            "post_psf_sigma": POST_PSF_SIGMA,
            "dither_std": DITHER_STD,
            "nir_colormap": "inferno",
            "luminance_norm": "per_disc_equalized_mean_std",
        },
        "summary": {
            "num_sites": n,
            "quadrangles_used": sorted(set(m["quad"] for m in meta_sel)),
            "flip_true_count": int(sum(1 for v in gt_alignments.values() if v["flip"])),
            "flip_false_count": int(sum(1 for v in gt_alignments.values() if not v["flip"])),
            "total_png_bytes": total_bytes,
        },
        "selected_sites": [
            {"pool_id": m["pool_id"], "quad": m["quad"], "x0_m": m["x0_m"], "y0_m": m["y0_m"], "half_m": m["half_m"]}
            for m in meta_sel
        ],
        "asset_sha256": dict(sorted(asset_sha256.items())),
    }
    (TASK_ROOT / "authoring" / "provenance.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")
    print(f"Built phys-mars-thermal-001: 32 PNGs ({total_bytes/1024:.1f} KiB), flips=8/8, quads={prov['summary']['quadrangles_used']}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=str, default=None, help="Optional local NPZ cache of pool20 tiles")
    ap.add_argument("--fetch-online", action="store_true", help="Fetch raw GeoTIFF windows directly from public USGS S3")
    ap.add_argument("--seed", type=int, default=None, help="Optional geometry seed (default: None / OS entropy)")
    args = ap.parse_args()

    pool_cfg = json.loads(MANIFEST_POOL.read_text(encoding="utf-8"))
    if args.cache and not args.fetch_online:
        npz = np.load(args.cache)
        raw = {k: npz[k] for k in ["CTX", "NIR"]}
    else:
        raw = fetch_pool_online(pool_cfg)
    build_task(raw, pool_cfg, seed=args.seed)


if __name__ == "__main__":
    main()
