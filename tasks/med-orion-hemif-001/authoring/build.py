#!/usr/bin/env python3
"""Reproducible builder for `med-orion-hemif-001`.

Builds 16 shuffled circular 240x240 brightfield H&E histology discs and
16 independently shuffled circular 104x104 same-section AF1-subtracted
single-marker pan-leukocyte immune-infiltrate immunofluorescence sub-ROIs
(CD45, perceptually uniform viridis LUT; nuclear Hoechst, epithelial Pan-CK,
Ki-67, and smooth-muscle SMA excluded) from public NCI HTAN / Harvard LSP
ORION-CRC whole-slide OME-TIFFs (s3://lin-2023-orion-crc/data, CC BY 4.0).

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

HE_SIZE = 240
HE_RADIUS = 114
MIF_SIZE = 104
MIF_RADIUS = 48
PRE_BLUR_SIGMA = 0.85
POST_PSF_SIGMA = 0.65
DITHER_STD = 1.40
MIF_PEDESTAL = 12.0
MIF_READ_NOISE = 3.0
POS_TOL_PX = 18.0
ANG_TOL_DEG = 15.0


def fetch_pool_online(pool_cfg: Dict[str, Any]) -> Dict[str, np.ndarray]:
    """Fetch 480x480 crops directly from public anonymous AWS S3 via HTTP range reads."""
    import rasterio
    from rasterio.windows import Window

    os.environ["GDAL_DISABLE_READDIR_ON_OPEN"] = "EMPTY_DIR"
    os.environ["CPL_VSIL_CURL_ALLOWED_EXTENSIONS"] = ".tif,.tiff"

    bucket = pool_cfg["source_bucket"].rstrip("/")
    ch_dirs = pool_cfg["channels"]
    fetch_sz = int(pool_cfg["fetch_size_px"])
    sites = pool_cfg["sites"]

    n = len(sites)
    HE = np.zeros((n, fetch_sz, fetch_sz, 3), dtype=np.uint8)
    CD45 = np.zeros((n, fetch_sz, fetch_sz), dtype=np.uint16)
    AF1 = np.zeros((n, fetch_sz, fetch_sz), dtype=np.uint16)

    by_slide: Dict[str, List[int]] = {}
    for idx, s in enumerate(sites):
        by_slide.setdefault(s["slide"], []).append(idx)

    for slide, idxs in by_slide.items():
        he_url = f"/vsicurl/{bucket}/{sites[idxs[0]]['he_key']}"
        mif_base = f"/vsicurl/{bucket}/{sites[idxs[0]]['mif_key']}"

        def read_batch(url: str, is_rgb: bool) -> List[Tuple[int, np.ndarray]]:
            out = []
            with rasterio.open(url) as src:
                for i in idxs:
                    s = sites[i]
                    half = int(s["win_native"]) // 2
                    win = Window(int(s["cx"]) - half, int(s["cy"]) - half, int(s["win_native"]), int(s["win_native"]))
                    if is_rgb:
                        arr = np.transpose(src.read(window=win, out_shape=(3, fetch_sz, fetch_sz)), (1, 2, 0))
                    else:
                        arr = src.read(1, window=win, out_shape=(fetch_sz, fetch_sz))
                    out.append((i, arr))
            return out

        with ThreadPoolExecutor(max_workers=3) as ex:
            f_he = ex.submit(read_batch, he_url, True)
            f_cd = ex.submit(read_batch, f"GTIFF_DIR:{ch_dirs['CD45']}:{mif_base}", False)
            f_af = ex.submit(read_batch, f"GTIFF_DIR:{ch_dirs['AF1']}:{mif_base}", False)
            for i, a in f_he.result():
                HE[i] = a
            for i, a in f_cd.result():
                CD45[i] = a
            for i, a in f_af.result():
                AF1[i] = a

    return {"HE": HE, "CD45": CD45, "AF1": AF1}


def af1_subtract_per_slide(
    marker: np.ndarray,
    af1: np.ndarray,
    slides: List[str],
    p_lo: float = 76.0,
    p_hi: float = 99.2,
    gamma: float = 0.72,
) -> np.ndarray:
    """Linear AF1 autofluorescence regression subtraction + dark-floor normalization per slide."""
    out = np.zeros(marker.shape, dtype=np.float32)
    for sl in sorted(set(slides)):
        idxs = [i for i, s in enumerate(slides) if s == sl]
        ms = marker[idxs].astype(np.float64)
        afs = af1[idxs].astype(np.float64)
        mf, af = ms.ravel(), afs.ravel()
        mask = mf <= np.percentile(mf, 70)
        af_m, mf_m = af[mask], mf[mask]
        af_std = max(float(af_m.std()), 1.0)
        slope = max(0.0, float(np.cov(af_m, mf_m)[0, 1] / (af_std ** 2)))
        intercept = float(mf_m.mean() - slope * af_m.mean())
        res = ms - (slope * afs + intercept)
        floor = max(0.0, float(np.percentile(res, p_lo)))
        hi_g = float(np.percentile(res, 99.2))
        for lk, gi in enumerate(idxs):
            a = res[lk]
            hi = max(float(np.percentile(a, p_hi)), floor + 0.35 * (hi_g - floor))
            x = np.clip((a - floor) / max(hi - floor, 1.0), 0.0, 1.0)
            out[gi] = np.power(x, gamma) * 238.0
    return out


def equalize_he_lab(he_stack: np.ndarray) -> np.ndarray:
    """Reinhard Lab chromaticity equalization across all selected H&E tiles."""
    labs = [cv2.cvtColor(h, cv2.COLOR_RGB2LAB).astype(np.float32) for h in he_stack]
    tgt_mean = np.mean([l.reshape(-1, 3).mean(axis=0) for l in labs], axis=0)
    tgt_std = np.mean([l.reshape(-1, 3).std(axis=0) for l in labs], axis=0)
    out = np.zeros_like(he_stack)
    for i, l in enumerate(labs):
        lm = l.reshape(-1, 3).mean(axis=0)
        ls = np.maximum(l.reshape(-1, 3).std(axis=0), 1.0)
        eq = l.copy()
        eq[:, :, 0] = 0.5 * l[:, :, 0] + 0.5 * ((l[:, :, 0] - lm[0]) * (tgt_std[0] / ls[0]) + tgt_mean[0])
        eq[:, :, 1] = (l[:, :, 1] - lm[1]) * (tgt_std[1] / ls[1]) + tgt_mean[1]
        eq[:, :, 2] = (l[:, :, 2] - lm[2]) * (tgt_std[2] / ls[2]) + tgt_mean[2]
        out[i] = cv2.cvtColor(np.clip(eq, 0, 255).astype(np.uint8), cv2.COLOR_LAB2RGB)
    return out


def smooth_rgb(img: np.ndarray, sigma: float) -> np.ndarray:
    out = np.empty_like(img, dtype=np.float32)
    for c in range(3):
        out[:, :, c] = gaussian_filter(img[:, :, c].astype(np.float32), sigma=sigma, mode="reflect")
    return out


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

    slides_all = [s["slide"] for s in sites]
    # Pure single-marker pan-leukocyte immune-infiltrate fluorescence (CD45) after per-slide AF1
    # autofluorescence subtraction. Epithelial tumor glands, colonic crypts, smooth muscle, and
    # acellular collagen stroma remain dark while lamina propria immune corridors, lymphoid
    # follicles, and peritumoral leukocyte bands glow brightly — creating strong topological
    # negative-space correspondence for human pathologists while defeating stain-deconvolution,
    # fine-bandpass, orientation-tensor, NGF, and MIND shortcuts.
    M2_all = af1_subtract_per_slide(raw["CD45"], raw["AF1"], slides_all, p_lo=76.0, p_hi=99.2, gamma=0.72)

    HE_sel = equalize_he_lab(raw["HE"][sel_idxs])
    M2_sel = M2_all[sel_idxs]
    meta_sel = [sites[i] for i in sel_idxs]

    # Independent shuffles for H&E and mIF IDs + balanced 8/8 chirality flips
    n = 16
    he_perm = geom_rng.permutation(n)   # he_{k+1} comes from site he_perm[k]
    mif_perm = geom_rng.permutation(n)  # mif_{i+1} comes from site mif_perm[i]
    site_to_he_id = {int(site_i): f"he_{k + 1:02d}" for k, site_i in enumerate(he_perm)}
    flips = np.array([True] * (n // 2) + [False] * (n // 2), dtype=bool)
    geom_rng.shuffle(flips)

    assets_dir = TASK_ROOT / "environment" / "assets"
    he_dir = assets_dir / "he"
    mif_dir = assets_dir / "mif"
    he_dir.mkdir(parents=True, exist_ok=True)
    mif_dir.mkdir(parents=True, exist_ok=True)

    # Precompute circular masks
    yh, xh = np.mgrid[0:HE_SIZE, 0:HE_SIZE].astype(np.float32)
    he_mask = ((xh - HE_SIZE / 2.0) ** 2 + (yh - HE_SIZE / 2.0) ** 2) <= (HE_RADIUS ** 2)
    ym, xm = np.mgrid[0:MIF_SIZE, 0:MIF_SIZE].astype(np.float32)
    mif_mask = ((xm - MIF_SIZE / 2.0) ** 2 + (ym - MIF_SIZE / 2.0) ** 2) <= (MIF_RADIUS ** 2)
    mif_core = ((xm - MIF_SIZE / 2.0) ** 2 + (ym - MIF_SIZE / 2.0) ** 2) <= ((MIF_RADIUS * 0.72) ** 2)

    # Per-site optical disc transforms (from 480x480 native pre-blurred grid -> 240x240 disc)
    src_sz = float(HE_sel.shape[1])  # 480.0
    src_c = src_sz / 2.0
    base_scale = HE_SIZE / src_sz    # 0.50 (2x oversampled native -> 1x disc)

    site_he_params: Dict[int, Tuple[float, float]] = {}
    asset_sha256: Dict[str, str] = {}

    for k, site_i in enumerate(he_perm):
        site_i = int(site_i)
        he_id = f"he_{k + 1:02d}"
        sc_ang = float(geom_rng.uniform(0.0, 360.0))
        sc_jit = float(geom_rng.uniform(0.92, 1.08))
        site_he_params[site_i] = (sc_ang, sc_jit)

        th = np.deg2rad(sc_ang)
        c, s = float(np.cos(th)), float(np.sin(th))
        inv_s = 1.0 / (base_scale * sc_jit)
        dx = (xh - HE_SIZE / 2.0) * inv_s
        dy = (yh - HE_SIZE / 2.0) * inv_s
        sx = (src_c + c * dx + s * dy).astype(np.float32)
        sy = (src_c - s * dx + c * dy).astype(np.float32)

        he_pre = smooth_rgb(HE_sel[site_i], PRE_BLUR_SIGMA)
        he_warped = cv2.remap(he_pre, sx, sy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        he_psf = smooth_rgb(he_warped, POST_PSF_SIGMA)
        he_noisy = he_psf + dither_rng.normal(0.0, DITHER_STD, size=he_psf.shape).astype(np.float32)
        he_u8 = np.clip(np.rint(he_noisy), 0, 255).astype(np.uint8)
        he_u8[~he_mask] = 0

        rel = f"he/{he_id}.png"
        asset_sha256[rel] = save_stripped_png(he_u8, assets_dir / rel)

    gt_alignments: Dict[str, Dict[str, Any]] = {}
    solve_alignments: Dict[str, Dict[str, Any]] = {}

    for i, site_i in enumerate(mif_perm):
        site_i = int(site_i)
        mif_id = f"mif_{i + 1:02d}"
        he_id = site_to_he_id[site_i]
        sc_ang, sc_jit = site_he_params[site_i]
        flip = bool(flips[i])
        mif_pre = gaussian_filter(M2_sel[site_i], sigma=PRE_BLUR_SIGMA, mode="reflect")

        # Draw off-center placement strictly inside optical disc; ensure rich fluorescence landmarks inside core + disc
        best_tuple = None
        for _attempt in range(48):
            r_off = float(geom_rng.uniform(18.0, 46.0))
            phi = float(geom_rng.uniform(0.0, 2.0 * np.pi))
            cx = HE_SIZE / 2.0 + r_off * float(np.cos(phi))
            cy = HE_SIZE / 2.0 + r_off * float(np.sin(phi))
            ang_deg = float(geom_rng.uniform(0.0, 360.0))
            s_rel = float(geom_rng.uniform(0.90, 1.10))

            u = xm - MIF_SIZE / 2.0
            v = ym - MIF_SIZE / 2.0
            u_p = -u if flip else u
            tm = np.deg2rad(ang_deg)
            cm, sm_ = float(np.cos(tm)), float(np.sin(tm))
            ox = cx + s_rel * (cm * u_p - sm_ * v)
            oy = cy + s_rel * (sm_ * u_p + cm * v)

            th = np.deg2rad(sc_ang)
            ch, sh = float(np.cos(th)), float(np.sin(th))
            inv_s = 1.0 / (base_scale * sc_jit)
            dx = (ox - HE_SIZE / 2.0) * inv_s
            dy = (oy - HE_SIZE / 2.0) * inv_s
            sx = (src_c + ch * dx + sh * dy).astype(np.float32)
            sy = (src_c - sh * dx + ch * dy).astype(np.float32)

            mif_warped = cv2.remap(mif_pre, sx, sy, interpolation=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
            mif_psf = gaussian_filter(mif_warped, sigma=POST_PSF_SIGMA, mode="reflect")
            cov_all = float((mif_psf[mif_mask] > 28.0).mean())
            cov_core = float((mif_psf[mif_core] > 32.0).mean())
            score = min(cov_all, cov_core)
            if best_tuple is None or score > best_tuple[0]:
                best_tuple = (score, cx, cy, ang_deg, s_rel, mif_psf)
            if cov_all >= 0.17 and cov_core >= 0.14:
                break

        _, cx, cy, ang_deg, s_rel, mif_psf = best_tuple
        mif_noisy = MIF_PEDESTAL + mif_psf + dither_rng.normal(0.0, MIF_READ_NOISE, size=mif_psf.shape).astype(np.float32)
        mif_scalar_u8 = np.clip(np.rint(mif_noisy), 0, 255).astype(np.uint8)
        mif_rgb = cv2.cvtColor(cv2.applyColorMap(mif_scalar_u8, cv2.COLORMAP_VIRIDIS), cv2.COLOR_BGR2RGB)
        mif_rgb[~mif_mask] = 0

        rel = f"mif/{mif_id}.png"
        asset_sha256[rel] = save_stripped_png(mif_rgb, assets_dir / rel)

        gt_alignments[mif_id] = {
            "he_id": he_id,
            "center": [round(cx, 2), round(cy, 2)],
            "flip": flip,
            "angle_deg": round(ang_deg, 2),
            "rel_scale": round(s_rel, 4),
            "he_disc_angle_deg": round(sc_ang, 2),
            "pool_id": int(meta_sel[site_i]["pool_id"]),
            "slide": meta_sel[site_i]["slide"],
        }
        solve_alignments[mif_id] = {
            "he_id": he_id,
            "center": [round(cx, 2), round(cy, 2)],
            "flip": flip,
            "angle_deg": round(ang_deg, 2),
        }

    # Write manifest.json (ZERO GT, ZERO slide IDs, ZERO timestamps)
    manifest = {
        "task_id": "med-orion-hemif-001",
        "he_discs": [f"he/he_{i:02d}.png" for i in range(1, n + 1)],
        "mif_subrois": [f"mif/mif_{i:02d}.png" for i in range(1, n + 1)],
        "he_size_px": HE_SIZE,
        "he_radius_px": HE_RADIUS,
        "mif_size_px": MIF_SIZE,
        "mif_radius_px": MIF_RADIUS,
        "mif_modality": "single-marker AF1-subtracted pan-leukocyte immune-infiltrate immunofluorescence (CD45), viridis colormap",
        "scale_jitter_range": [0.90, 1.10],
        "convention": "flip_horizontal_first_then_rotate_clockwise",
    }
    (assets_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Write tests/ground_truth.json
    gt_payload = {
        "task_id": "med-orion-hemif-001",
        "he_size_px": HE_SIZE,
        "mif_size_px": MIF_SIZE,
        "pos_tolerance_px": POS_TOL_PX,
        "angle_tolerance_deg": ANG_TOL_DEG,
        "valid_he_ids": [f"he_{i:02d}" for i in range(1, n + 1)],
        "alignments": gt_alignments,
    }
    gt_path = TASK_ROOT / "tests" / "ground_truth.json"
    gt_path.parent.mkdir(parents=True, exist_ok=True)
    gt_path.write_text(json.dumps(gt_payload, indent=2) + "\n", encoding="utf-8")

    # Write solution/solve.sh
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

    # Write authoring/provenance.json (ZERO build seed, ZERO local paths)
    total_bytes = sum((assets_dir / rel).stat().st_size for rel in asset_sha256)
    prov = {
        "task_id": "med-orion-hemif-001",
        "source": {
            "dataset": "ORION-CRC Same-Section H&E and 19-Channel Multiplex Immunofluorescence Atlas",
            "citation": "Lin et al., Nature Cancer 4:1036-1052 (2023), DOI 10.1038/s43018-023-00576-1",
            "bucket": "s3://lin-2023-orion-crc/data",
            "scan_batch_date": "2022-01-06",
            "license": "CC BY 4.0",
        },
        "rng_policy": {
            "geometry_and_shuffle": "os_entropy_unseeded_default",
            "pixel_dither": "separate_unseeded_os_entropy",
        },
        "optics": {
            "he_size_px": HE_SIZE,
            "he_radius_px": HE_RADIUS,
            "mif_size_px": MIF_SIZE,
            "mif_radius_px": MIF_RADIUS,
            "pre_blur_sigma": PRE_BLUR_SIGMA,
            "post_psf_sigma": POST_PSF_SIGMA,
            "dither_std": DITHER_STD,
            "mif_pedestal": MIF_PEDESTAL,
            "mif_read_noise": MIF_READ_NOISE,
            "mif_marker": "single-marker AF1-subtracted CD45 (pan-leukocyte) rendered with viridis LUT",
            "excluded_channels": ["Hoechst (all nuclei)", "Pan-CK (epithelium)", "Ki-67 (proliferating nuclei)", "SMA (smooth muscle)", "AF1 (autofluorescence, regressed out)"],
            "he_color_norm": "reinhard_lab_chromaticity_equalization",
        },
        "summary": {
            "num_sites": n,
            "slides_used": sorted(set(m["slide"] for m in meta_sel)),
            "flip_true_count": int(sum(1 for v in gt_alignments.values() if v["flip"])),
            "flip_false_count": int(sum(1 for v in gt_alignments.values() if not v["flip"])),
            "total_png_bytes": total_bytes,
        },
        "selected_sites": [
            {"pool_id": m["pool_id"], "slide": m["slide"], "cx": m["cx"], "cy": m["cy"], "win_native": m["win_native"]}
            for m in meta_sel
        ],
        "asset_sha256": dict(sorted(asset_sha256.items())),
    }
    (TASK_ROOT / "authoring" / "provenance.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")
    print(f"Built med-orion-hemif-001 (CD45 104px viridis): 32 PNGs ({total_bytes/1024:.1f} KiB), flips=8/8, slides={prov['summary']['slides_used']}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", type=str, default=None, help="Optional local NPZ cache of pool20 tiles")
    ap.add_argument("--fetch-online", action="store_true", help="Fetch raw OME-TIFF tiles directly from public S3")
    ap.add_argument("--seed", type=int, default=None, help="Optional geometry seed (default: None / OS entropy)")
    args = ap.parse_args()

    pool_cfg = json.loads(MANIFEST_POOL.read_text(encoding="utf-8"))
    if args.cache and not args.fetch_online:
        npz = np.load(args.cache)
        raw = {k: npz[k] for k in ["HE", "CD45", "AF1"]}
    else:
        raw = fetch_pool_online(pool_cfg)
    build_task(raw, pool_cfg, seed=args.seed)


if __name__ == "__main__":
    main()
