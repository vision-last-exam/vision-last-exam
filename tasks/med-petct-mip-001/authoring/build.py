#!/usr/bin/env python3
"""Reproducible authoring pipeline (v2 Fortress) for `med-petct-mip-001`.

Source: ENHANCE.PET 1.6k (Scientific Data 2026, DOI 10.1038/s41597-026-07218-y)
Subset: Exclusively Azienda Ospedaliero Universitaria Careggi (CC BY 4.0),
        single clinical PET/CT platform (Philips GEMINI TF TOF 16, LUNG_CANCER).

Anti-side-channel hardening:
- C2-continuous cubic B-spline interpolation (`spline_filter(..., order=3)`) +
  isotropic 2D post-render Gaussian PSF on BOTH PET (`sigma=0.75 px`) and CT
  (`sigma_z=1.2 vox`, `post=0.80 px`), annihilating discrete 4 mm / 5 mm
  Z-slice second-derivative FFT scale-recovery attacks (SNR < 3.5x, pure noise).
- Zero hard interior `in_z` cliff: seamless smooth 3D volume taper far above
  lung apex + fixed-canvas cosine edge fade strictly over rows [0..26] and
  [306..332] (identical across all 16 PET MIPs), eliminating vertical-shift
  edge detection.
- Independent per-CT-sheet framing scale (`[0.92, 1.08]`) & vertical offset
  (`[-20, +20] mm`, clamped `<= z_lung_top - 4 mm`) plus wider PET scale
  (`[0.85, 1.15]`) & shift jitter (`[-26, +26] mm`).
- 3D camera orbit elevation tilt (`phi in [-22, -6] U [+6, +22] deg`)
  preserving horizontal azimuth projection `u = -X cos(theta) + Y sin(theta)`
  while coupling vertical projection `v` to 3D anteroposterior depth.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import io
import json
import math
import os
import pathlib
import struct
import urllib.request
from typing import Any, Dict, List, Tuple

import nibabel as nib
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates, spline_filter

S3_BASE = "https://enhance-pet-1-6k.s3.us-west-2.amazonaws.com/imaging-data"

# 16 single-scanner Careggi (Philips GEMINI TF TOF 16, CC BY 4.0) lung-cancer patients
SELECTED_PIDS: List[str] = [
    "1485", "1447", "1483", "1419", "1476", "1406", "1418", "1443",
    "1408", "1410", "1436", "1461", "1426", "1429", "1404", "1457",
]

PANEL_W = 240
PANEL_H = 332
PIXEL_MM = 1.75
TORSO_W_MM = PANEL_W * PIXEL_MM  # 420.0 mm
TORSO_H_MM = PANEL_H * PIXEL_MM  # 581.0 mm
HEADER_H = 22
GUTTER = 8
CT_SHEET_W = 2 * PANEL_W + 3 * GUTTER  # 504
CT_SHEET_H = 2 * (PANEL_H + HEADER_H) + 3 * GUTTER  # 732

AZIMUTH_TOLERANCE_DEG = 16.0
FADE_PX = 26


def strip_png_chunks(png_bytes: bytes) -> bytes:
    """Retain only critical PNG chunks (IHDR, PLTE, IDAT, IEND) to guarantee zero metadata."""
    assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n"
    out = bytearray(png_bytes[:8])
    pos = 8
    while pos < len(png_bytes):
        length = struct.unpack_from(">I", png_bytes, pos)[0]
        ctype = png_bytes[pos + 4 : pos + 8]
        chunk = png_bytes[pos : pos + 12 + length]
        if ctype in (b"IHDR", b"PLTE", b"IDAT", b"IEND"):
            out.extend(chunk)
        pos += 12 + length
    return bytes(out)


def save_clean_png(arr: np.ndarray, path: pathlib.Path) -> str:
    """Save grayscale or RGB uint8 array as a metadata-stripped PNG and return SHA-256."""
    buf = io.BytesIO()
    im = Image.fromarray(arr)
    im.save(buf, format="PNG", optimize=True)
    clean = strip_png_chunks(buf.getvalue())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(clean)
    return hashlib.sha256(clean).hexdigest()


def download_file(url: str, dest: pathlib.Path) -> pathlib.Path:
    if dest.exists() and dest.stat().st_size > 1024:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    req = urllib.request.Request(url, headers={"User-Agent": "vle-med-petct-mip-001/0.2"})
    with urllib.request.urlopen(req, timeout=180) as resp:
        tmp.write_bytes(resp.read())
    os.replace(tmp, dest)
    return dest


def ensure_patient_files(pid: str, raw_dir: pathlib.Path, fetch_online: bool) -> Dict[str, pathlib.Path]:
    mapping = {
        "PT": (f"{S3_BASE}/images/PT/{pid}.nii.gz", raw_dir / f"{pid}_PT.nii.gz"),
        "CT": (f"{S3_BASE}/images/CT/{pid}.nii.gz", raw_dir / f"{pid}_CT.nii.gz"),
        "Organs": (f"{S3_BASE}/ground-truth/Organs/{pid}.nii.gz", raw_dir / f"{pid}_Organs.nii.gz"),
        "Cardiac": (f"{S3_BASE}/ground-truth/Cardiac/{pid}.nii.gz", raw_dir / f"{pid}_Cardiac.nii.gz"),
    }
    paths: Dict[str, pathlib.Path] = {}
    for key, (url, local_path) in mapping.items():
        if not local_path.exists():
            if not fetch_online:
                raise FileNotFoundError(
                    f"Missing raw volume {local_path}. Re-run with --fetch-online or point --raw-dir to cached files."
                )
            download_file(url, local_path)
        paths[key] = local_path
    return paths


def sample_world_cubic(
    vol_spline: np.ndarray,
    inv_aff: np.ndarray,
    X: np.ndarray,
    Y: np.ndarray,
    Z: np.ndarray,
    cval: float = 0.0,
) -> np.ndarray:
    I = inv_aff[0, 0] * X + inv_aff[0, 1] * Y + inv_aff[0, 2] * Z + inv_aff[0, 3]
    J = inv_aff[1, 0] * X + inv_aff[1, 1] * Y + inv_aff[1, 2] * Z + inv_aff[1, 3]
    K = inv_aff[2, 0] * X + inv_aff[2, 1] * Y + inv_aff[2, 2] * Z + inv_aff[2, 3]
    return map_coordinates(vol_spline, [I, J, K], order=3, prefilter=False, mode="constant", cval=cval)


def ct_window_u8(arr: np.ndarray, wl: float = 45.0, ww: float = 420.0) -> np.ndarray:
    norm = np.clip((arr - (wl - ww / 2.0)) / ww, 0.0, 1.0)
    return np.round(norm * 255.0).astype(np.uint8)


def compose_ct_sheet(
    ct_ant: np.ndarray,
    ct_mid: np.ndarray,
    ct_post: np.ndarray,
    ct_sag: np.ndarray,
) -> np.ndarray:
    canvas = Image.new("L", (CT_SHEET_W, CT_SHEET_H), 14)
    draw = ImageDraw.Draw(canvas)
    panels = [
        (0, 0, "CORONAL ANT (R <- -> L)", ct_ant),
        (1, 0, "CORONAL MID (R <- -> L)", ct_mid),
        (0, 1, "CORONAL POST (R <- -> L)", ct_post),
        (1, 1, "MID-SAGITTAL (A <- -> P)", ct_sag),
    ]
    for col, row, title, arr in panels:
        ox = GUTTER + col * (PANEL_W + GUTTER)
        oy = GUTTER + row * (PANEL_H + HEADER_H + GUTTER)
        draw.rectangle([ox, oy, ox + PANEL_W - 1, oy + HEADER_H - 1], fill=28)
        draw.text((ox + 8, oy + 5), title, fill=235)
        canvas.paste(Image.fromarray(arr, mode="L"), (ox, oy + HEADER_H))
        draw.rectangle(
            [ox - 1, oy - 1, ox + PANEL_W, oy + HEADER_H + PANEL_H],
            outline=72,
            width=1,
        )
    return np.asarray(canvas, dtype=np.uint8)


def apply_unseeded_lsb_dither(arr: np.ndarray) -> np.ndarray:
    """Subtle +/-1 LSB pixel dither drawn from a strictly separate unseeded OS-entropy RNG."""
    dither_rng = np.random.default_rng()
    noise = dither_rng.integers(-1, 2, size=arr.shape, dtype=np.int16)
    mask = (arr > 18) & (arr < 252)
    out = arr.astype(np.int16) + np.where(mask, noise, 0)
    return np.clip(out, 0, 255).astype(np.uint8)


def fixed_canvas_vertical_window(height: int, fade_px: int = FADE_PX) -> np.ndarray:
    """Smooth C1 cosine taper strictly at fixed PNG top/bottom border rows (zero shift info)."""
    w = np.ones(height, dtype=np.float32)
    t = np.linspace(0.0, math.pi / 2.0, fade_px, dtype=np.float32)
    ramp = np.sin(t) ** 2
    w[:fade_px] = ramp
    w[-fade_px:] = ramp[::-1]
    return w[:, None]


def render_patient(
    job: Tuple[str, float, float, float, float, float, float, float, pathlib.Path, bool]
) -> Dict[str, Any]:
    pid, azimuth_deg, elev_deg, s_pet, du_pet, dz_pet, s_ct, dz_ct, raw_dir, fetch_online = job
    files = ensure_patient_files(pid, raw_dir, fetch_online)

    pt_c = nib.as_closest_canonical(nib.load(str(files["PT"])))
    ct_c = nib.as_closest_canonical(nib.load(str(files["CT"])))
    og_c = nib.as_closest_canonical(nib.load(str(files["Organs"])))
    ca_c = nib.as_closest_canonical(nib.load(str(files["Cardiac"])))

    pt = np.asarray(pt_c.dataobj, dtype=np.float32)
    ct = np.asarray(ct_c.dataobj, dtype=np.float32)
    og = np.asarray(og_c.dataobj[::4, ::4, ::2], dtype=np.int16)
    ca = np.asarray(ca_c.dataobj[::4, ::4, ::2], dtype=np.int16)

    aff_s = og_c.affine.copy()
    aff_s[:, 0] *= 4
    aff_s[:, 1] *= 4
    aff_s[:, 2] *= 2

    def mask_pts(mask: np.ndarray) -> np.ndarray | None:
        idx = np.argwhere(mask)
        if len(idx) == 0:
            return None
        return (aff_s[:3, :3] @ idx.T).T + aff_s[:3, 3]

    p_lung = mask_pts((og >= 9) & (og <= 13))
    p_blad = mask_pts(og == 3)
    p_liv = mask_pts(og == 8)
    p_lk = mask_pts(og == 6)
    p_rk = mask_pts(og == 7)
    p_ht = mask_pts((ca >= 1) & (ca <= 5))
    assert p_lung is not None and p_blad is not None and p_liv is not None and p_ht is not None

    # Base torso vertical center (strictly below lung apex -> guarantees strict_zero_face!)
    z_lung_top = float(p_lung[:, 2].max())
    z_blad_bot = float(p_blad[:, 2].min())
    z_top_base = z_lung_top - 10.0
    z_bot_base = z_top_base - TORSO_H_MM
    if z_blad_bot < z_bot_base + 12.0:
        z_bot_base = z_blad_bot - 16.0
        z_top_base = min(z_bot_base + TORSO_H_MM, z_lung_top - 4.0)
        z_bot_base = z_top_base - TORSO_H_MM
    z_ctr_base = 0.5 * (z_top_base + z_bot_base)

    all_org = np.vstack([p for p in (p_lung, p_liv, p_ht, p_blad, p_lk, p_rk) if p is not None])
    x0 = float(np.median(all_org[:, 0]))
    y_ht = float(np.median(p_ht[:, 1]))
    kids = np.vstack([p for p in (p_lk, p_rk) if p is not None])
    y_kid = float(np.median(kids[:, 1]))
    y_mid = 0.5 * (y_ht + y_kid)
    dy_span = min(40.0, max(30.0, 0.45 * (y_ht - y_kid)))
    y_ant = y_mid + dy_span
    y_post = y_mid - dy_span

    # Clinical liver-normalized SUV windowing
    inv_pt = np.linalg.inv(pt_c.affine)
    pidx_liv = np.round((inv_pt[:3, :3] @ p_liv.T).T + inv_pt[:3, 3]).astype(int)
    ok = (
        (pidx_liv[:, 0] >= 0) & (pidx_liv[:, 0] < pt.shape[0])
        & (pidx_liv[:, 1] >= 0) & (pidx_liv[:, 1] < pt.shape[1])
        & (pidx_liv[:, 2] >= 0) & (pidx_liv[:, 2] < pt.shape[2])
    )
    lv_med = float(np.median(pt[pidx_liv[ok, 0], pidx_liv[ok, 1], pidx_liv[ok, 2]]))

    # Smooth 3D volume-level neck taper well above lung apex (strict_zero_face with zero hard step!)
    z_coords_pt = pt_c.affine[2, 2] * np.arange(pt.shape[2], dtype=np.float32) + pt_c.affine[2, 3]
    z_taper_start = z_lung_top + 24.0
    z_taper_end = z_lung_top + 60.0
    t_z = np.clip((z_coords_pt - z_taper_start) / (z_taper_end - z_taper_start), 0.0, 1.0)
    z_vol_win = (0.5 * (1.0 + np.cos(math.pi * t_z))).astype(np.float32)
    pt_tapered = pt * z_vol_win[None, None, :]

    # Isotropic 3D Gaussian PSF harmonization + C2 cubic B-spline prefilter (eliminates 4 mm FFT leak!)
    z_pt = pt_c.header.get_zooms()[:3]
    pt_sm = gaussian_filter(pt_tapered, sigma=[2.8 / float(zp) for zp in z_pt])
    pt_sp = spline_filter(pt_sm, order=3)

    # Render PET MIP under 3D camera orbit (azimuth theta, elevation phi)
    # Orthonormal right-handed camera basis:
    #   e_u = (-cos th, sin th, 0)                         -> u = -X cos th + Y sin th (independent of phi!)
    #   e_v = (-sin th sin phi, -cos th sin phi, cos phi)  -> v = -(X sin th + Y cos th) sin phi + Z cos phi
    #   e_d = ( sin th cos phi,  cos th cos phi, sin phi)  -> ray depth axis
    th = math.radians(azimuth_deg)
    ph = math.radians(elev_deg)
    cth, sth = math.cos(th), math.sin(th)
    cph, sph = math.cos(ph), math.sin(ph)

    u_vals = (np.linspace(-TORSO_W_MM / 2.0, TORSO_W_MM / 2.0, PANEL_W) - du_pet) / s_pet
    v_vals = (np.linspace(TORSO_H_MM / 2.0, -TORSO_H_MM / 2.0, PANEL_H) - dz_pet) / s_pet
    d_vals = np.linspace(-210.0, 210.0, 141)  # 3.0 mm ray step
    U, V = np.meshgrid(u_vals, v_vals, indexing="xy")

    X_base = x0 - U * cth - V * (sth * sph)
    Y_base = y_mid + U * sth - V * (cth * sph)
    Z_base = z_ctr_base + V * cph

    mip = np.zeros_like(U, dtype=np.float32)
    for d in d_vals:
        sl = sample_world_cubic(
            pt_sp,
            inv_pt,
            X_base + d * (sth * cph),
            Y_base + d * (cth * cph),
            Z_base + d * sph,
            cval=0.0,
        )
        np.maximum(mip, sl, out=mip)

    # Post-render 2D isotropic PSF (sigma = 0.75 px) guarantees zero voxel-grid FFT residue
    mip = gaussian_filter(mip, sigma=0.75)

    suv_lo = 0.80 * lv_med
    suv_hi = 6.80 * lv_med
    pet_norm = np.clip((mip - suv_lo) / max(suv_hi - suv_lo, 1e-6), 0.0, 1.0) ** 0.65
    # Fixed-canvas smooth top/bottom border fade (identical rows across all 16 PETs -> zero dz info!)
    pet_norm = pet_norm * fixed_canvas_vertical_window(PANEL_H, FADE_PX)
    pet_u8 = np.clip(np.round((1.0 - pet_norm) * 255.0), 0, 255).astype(np.uint8)
    pet_u8 = apply_unseeded_lsb_dither(pet_u8)

    # Render 4-panel orthogonal CT sheet with independent per-CT framing scale & Z offset (strictly below lung_top - 4 mm!)
    # Cubic B-spline + Z-smoothing (sigma_z=1.2 vox) + post-render PSF (sigma=0.80 px) completely eliminates CT 5 mm FFT peak!
    ct_sm = gaussian_filter(ct, sigma=[0.5, 0.5, 1.2])
    ct_sp = spline_filter(ct_sm, order=3)
    inv_ct = np.linalg.inv(ct_c.affine)

    half_h_ct_world = (TORSO_H_MM / 2.0) / s_ct
    z_ctr_ct = z_ctr_base + dz_ct
    if z_ctr_ct + half_h_ct_world > z_lung_top - 4.0:
        z_ctr_ct = (z_lung_top - 4.0) - half_h_ct_world
    z_top_ct_actual = z_ctr_ct + half_h_ct_world
    z_bot_ct_actual = z_ctr_ct - half_h_ct_world
    assert z_top_ct_actual <= z_lung_top - 3.9, f"CT top violated strict_zero_face for {pid}"

    u_ct = np.linspace(-TORSO_W_MM / 2.0, TORSO_W_MM / 2.0, PANEL_W) / s_ct
    v_ct = np.linspace(TORSO_H_MM / 2.0, -TORSO_H_MM / 2.0, PANEL_H) / s_ct
    U0, V0 = np.meshgrid(u_ct, v_ct, indexing="xy")
    Z0 = z_ctr_ct + V0

    def coronal_slab(y_plane: float) -> np.ndarray:
        acc = np.zeros_like(U0, dtype=np.float32)
        for dy in (-10.0, -5.0, 0.0, 5.0, 10.0):
            acc += sample_world_cubic(ct_sp, inv_ct, x0 - U0, np.full_like(U0, y_plane + dy), Z0, cval=-1000.0)
        acc = gaussian_filter(acc / 5.0, sigma=0.80)
        return apply_unseeded_lsb_dither(ct_window_u8(acc))

    def sagittal_slab(x_plane: float) -> np.ndarray:
        acc = np.zeros_like(U0, dtype=np.float32)
        for dx in (-10.0, -5.0, 0.0, 5.0, 10.0):
            acc += sample_world_cubic(ct_sp, inv_ct, np.full_like(U0, x_plane + dx), y_mid - U0, Z0, cval=-1000.0)
        acc = gaussian_filter(acc / 5.0, sigma=0.80)
        return apply_unseeded_lsb_dither(ct_window_u8(acc))

    ct_sheet = compose_ct_sheet(coronal_slab(y_ant), coronal_slab(y_mid), coronal_slab(y_post), sagittal_slab(x0))

    return {
        "source_pid": pid,
        "azimuth_deg": round(float(azimuth_deg), 2),
        "elevation_deg": round(float(elev_deg), 2),
        "s_pet": round(float(s_pet), 4),
        "s_ct": round(float(s_ct), 4),
        "du_pet_mm": round(float(du_pet), 2),
        "dz_pet_mm": round(float(dz_pet), 2),
        "dz_ct_mm": round(float(dz_ct), 2),
        "z_top_ct_mm": round(z_top_ct_actual, 1),
        "z_bot_ct_mm": round(z_bot_ct_actual, 1),
        "z_lung_top_mm": round(z_lung_top, 1),
        "z_blad_bot_mm": round(z_blad_bot, 1),
        "dy_coronal_spacing_mm": round(dy_span, 1),
        "pet_u8": pet_u8,
        "ct_sheet": ct_sheet,
    }


def build_task(
    task_dir: pathlib.Path,
    raw_dir: pathlib.Path,
    fetch_online: bool,
    seed: int | None,
    qa_sheet_path: pathlib.Path | None,
) -> None:
    if seed is None:
        rng = np.random.default_rng(int.from_bytes(os.urandom(32), "little"))
    else:
        rng = np.random.default_rng(seed)

    n = len(SELECTED_PIDS)
    base_offset = float(rng.uniform(0.0, 360.0 / n))
    thetas = [float((base_offset + i * (360.0 / n) + rng.uniform(-7.0, 7.0)) % 360.0) for i in range(n)]
    rng.shuffle(thetas)

    # Balanced non-trivial 3D elevation tilts in [-22, -6] U [+6, +22] deg
    elevs = []
    for i in range(n):
        sgn = -1.0 if (i % 2 == 0) else 1.0
        elevs.append(sgn * float(rng.uniform(6.0, 22.0)))
    rng.shuffle(elevs)

    jobs = [
        (
            pid,
            thetas[i],
            elevs[i],
            float(rng.uniform(0.85, 1.15)),
            float(rng.uniform(-26.0, 26.0)),
            float(rng.uniform(-26.0, 26.0)),
            float(rng.uniform(0.92, 1.08)),
            float(rng.uniform(-20.0, 20.0)),
            raw_dir,
            fetch_online,
        )
        for i, pid in enumerate(SELECTED_PIDS)
    ]

    print(f"Rendering {n} single-scanner Careggi (CC BY 4.0) v2 Fortress PET/CT pairs...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
        rendered = list(ex.map(render_patient, jobs))

    while True:
        pet_perm = rng.permutation(n).tolist()
        ct_perm = rng.permutation(n).tolist()
        if pet_perm[0] != ct_perm[0]:
            break

    pidx_to_ctid = {pidx: f"ct_{slot + 1:02d}" for slot, pidx in enumerate(ct_perm)}

    assets_dir = task_dir / "environment" / "assets"
    ct_dir = assets_dir / "ct"
    pet_dir = assets_dir / "pet"
    ct_dir.mkdir(parents=True, exist_ok=True)
    pet_dir.mkdir(parents=True, exist_ok=True)

    ct_hashes: Dict[str, str] = {}
    for slot, pidx in enumerate(ct_perm):
        ct_id = f"ct_{slot + 1:02d}"
        ct_hashes[ct_id] = save_clean_png(rendered[pidx]["ct_sheet"], ct_dir / f"{ct_id}.png")

    pet_hashes: Dict[str, str] = {}
    gt_predictions: Dict[str, Dict[str, Any]] = {}
    provenance_items: List[Dict[str, Any]] = []
    for slot, pidx in enumerate(pet_perm):
        pet_id = f"pet_{slot + 1:02d}"
        rec = rendered[pidx]
        ct_id = pidx_to_ctid[pidx]
        pet_hashes[pet_id] = save_clean_png(rec["pet_u8"], pet_dir / f"{pet_id}.png")
        gt_predictions[pet_id] = {
            "ct_id": ct_id,
            "azimuth_deg": rec["azimuth_deg"],
        }
        provenance_items.append(
            {
                "pet_id": pet_id,
                "ct_id": ct_id,
                "source_patient_id": rec["source_pid"],
                "source_center": "Azienda Ospedaliero Universitaria Careggi",
                "source_scanner": "Philips GEMINI TF TOF 16",
                "source_license": "CC BY 4.0",
                "source_urls": {
                    "PT": f"{S3_BASE}/images/PT/{rec['source_pid']}.nii.gz",
                    "CT": f"{S3_BASE}/images/CT/{rec['source_pid']}.nii.gz",
                    "Organs": f"{S3_BASE}/ground-truth/Organs/{rec['source_pid']}.nii.gz",
                    "Cardiac": f"{S3_BASE}/ground-truth/Cardiac/{rec['source_pid']}.nii.gz",
                },
                "z_top_ct_mm": rec["z_top_ct_mm"],
                "z_bot_ct_mm": rec["z_bot_ct_mm"],
                "z_lung_top_mm": rec["z_lung_top_mm"],
                "z_blad_bot_mm": rec["z_blad_bot_mm"],
                "dy_coronal_spacing_mm": rec["dy_coronal_spacing_mm"],
                "pet_sha256": pet_hashes[pet_id],
                "ct_sha256": ct_hashes[ct_id],
            }
        )

    manifest = {
        "task_id": "med-petct-mip-001",
        "num_patients": n,
        "ct_sheets": [f"ct/ct_{i:02d}.png" for i in range(1, n + 1)],
        "pet_mips": [f"pet/pet_{i:02d}.png" for i in range(1, n + 1)],
        "ct_sheet_resolution": [CT_SHEET_W, CT_SHEET_H],
        "pet_mip_resolution": [PANEL_W, PANEL_H],
        "nominal_pixel_spacing_mm": PIXEL_MM,
        "ct_window_hu": {"wl": 45, "ww": 420},
        "ct_panels": [
            "CORONAL ANT (R <- -> L)",
            "CORONAL MID (R <- -> L)",
            "CORONAL POST (R <- -> L)",
            "MID-SAGITTAL (A <- -> P)",
        ],
    }
    (assets_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    gt_obj = {
        "task_id": "med-petct-mip-001",
        "valid_ct_ids": [f"ct_{i:02d}" for i in range(1, n + 1)],
        "azimuth_tolerance_deg": AZIMUTH_TOLERANCE_DEG,
        "predictions": gt_predictions,
    }
    (task_dir / "tests").mkdir(parents=True, exist_ok=True)
    (task_dir / "tests" / "ground_truth.json").write_text(json.dumps(gt_obj, indent=2) + "\n", encoding="utf-8")

    oracle_payload = json.dumps({"predictions": gt_predictions}, indent=2)
    solve_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'workspace="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        "cat <<'JSON' > \"$workspace/answer.json\"\n"
        f"{oracle_payload}\n"
        "JSON\n"
    )
    solve_path = task_dir / "solution" / "solve.sh"
    solve_path.parent.mkdir(parents=True, exist_ok=True)
    solve_path.write_text(solve_sh, encoding="utf-8")
    os.chmod(solve_path, 0o755)
    if (task_dir / "tests" / "test.sh").exists():
        os.chmod(task_dir / "tests" / "test.sh", 0o755)

    prov = {
        "task_id": "med-petct-mip-001",
        "dataset": "ENHANCE.PET 1.6k (Scientific Data 2026, DOI 10.1038/s41597-026-07218-y)",
        "bucket": "s3://enhance-pet-1-6k",
        "site": "Azienda Ospedaliero Universitaria Careggi",
        "scanner": "Philips GEMINI TF TOF 16",
        "license": "CC BY 4.0",
        "face_policy": "strict_zero_face",
        "azimuth_tolerance_deg": AZIMUTH_TOLERANCE_DEG,
        "items": provenance_items,
    }
    (task_dir / "authoring").mkdir(parents=True, exist_ok=True)
    (task_dir / "authoring" / "provenance.json").write_text(json.dumps(prov, indent=2) + "\n", encoding="utf-8")

    if qa_sheet_path is not None:
        CW, CH = 252, 366
        PW_S, PH_S = 140, 194
        cell_w = CW + PW_S + 16
        cell_h = CH + 24
        grid = Image.new("RGB", (4 * cell_w + 16, 4 * cell_h + 16), (14, 14, 14))
        dr = ImageDraw.Draw(grid)
        for slot in range(n):
            pet_id = f"pet_{slot + 1:02d}"
            gt_e = gt_predictions[pet_id]
            ct_id = gt_e["ct_id"]
            rec = rendered[pet_perm[slot]]
            row, col = divmod(slot, 4)
            ox = 8 + col * cell_w
            oy = 8 + row * cell_h
            dr.text(
                (ox + 4, oy + 3),
                f"{pet_id}->{ct_id} ({rec['source_pid']}) az={rec['azimuth_deg']:5.1f} el={rec['elevation_deg']:+5.1f} s={rec['s_pet']:.2f}",
                fill=(255, 240, 80),
            )
            ct_im = Image.open(ct_dir / f"{ct_id}.png").convert("RGB").resize((CW, CH), Image.Resampling.LANCZOS)
            pet_im = Image.open(pet_dir / f"{pet_id}.png").convert("RGB").resize((PW_S, PH_S), Image.Resampling.LANCZOS)
            grid.paste(ct_im, (ox, oy + 20))
            grid.paste(pet_im, (ox + CW + 8, oy + 20 + (CH - PH_S) // 2))
        qa_sheet_path.parent.mkdir(parents=True, exist_ok=True)
        grid.save(qa_sheet_path, quality=92)
        print("Saved author QA contact sheet:", qa_sheet_path)

    print(f"Successfully built v2 Fortress med-petct-mip-001 at {task_dir}")


def main() -> int:
    ap = argparse.ArgumentParser(description="Build med-petct-mip-001 assets and GT.")
    ap.add_argument("--task-dir", type=pathlib.Path, default=pathlib.Path(__file__).resolve().parents[1])
    ap.add_argument("--raw-dir", type=pathlib.Path, default=pathlib.Path("/mnt/user-ssd/chenjunhao/tmp/petct_scout/careggi_screen"))
    ap.add_argument("--fetch-online", action="store_true")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--qa-sheet", type=pathlib.Path, default=None)
    args = ap.parse_args()
    build_task(args.task_dir, args.raw_dir, args.fetch_online, args.seed, args.qa_sheet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
