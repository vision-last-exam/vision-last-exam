#!/usr/bin/env python3
"""Reproducible asset and ground-truth generator for med-mri-t1-t2-oblique-001.

Inputs:
  Defaced 0.7 mm isotropic 3D T1w and T2w NIfTI volumes from OpenNeuro ds002330 (CC0 1.0):
  https://s3.amazonaws.com/openneuro.org/ds002330/<sub-XX>/anat/<sub-XX>_{T1w,T2w}.nii.gz

Usage:
  python3 authoring/generate_task.py --raw-dir /path/to/ds002330_nifti --task-dir . --out-dir /tmp/repro
"""

import argparse
import gzip
import json
import math
import struct
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

PARENT_SIZE = 384
QUERY_SIZE = 128
DEFAULT_NOISE_SEED = 2027010255


def read_nifti(path: Path) -> tuple[np.ndarray, np.ndarray]:
    with gzip.open(path, "rb") as f:
        hdr = f.read(348)
        vox_offset = int(struct.unpack("<f", hdr[108:112])[0])
        if vox_offset > 348:
            f.read(vox_offset - 348)
        raw = f.read()
    dims = struct.unpack("<8h", hdr[40:56])[1:4]
    datatype = struct.unpack("<h", hdr[70:72])[0]
    scl_slope, scl_inter = struct.unpack("<2f", hdr[112:120])
    if scl_slope == 0.0:
        scl_slope = 1.0
    srow = np.array([
        struct.unpack("<4f", hdr[280:296]),
        struct.unpack("<4f", hdr[296:312]),
        struct.unpack("<4f", hdr[312:328]),
        [0.0, 0.0, 0.0, 1.0],
    ], dtype=np.float64)
    dt_map = {2: np.uint8, 4: np.int16, 8: np.int32, 16: np.float32, 64: np.float64, 512: np.uint16}
    arr = np.frombuffer(raw, dtype=dt_map[datatype]).reshape(dims, order="F").astype(np.float32)
    return arr * scl_slope + scl_inter, srow


def circ_mask(sz: int, radius: float) -> np.ndarray:
    yy, xx = np.ogrid[:sz, :sz]
    c = (sz - 1) / 2.0
    return ((xx - c) ** 2 + (yy - c) ** 2) <= radius ** 2


def norm_u8(arr: np.ndarray, p_lo: float = 1.0, p_hi: float = 99.2) -> np.ndarray:
    lo, hi = np.percentile(arr.ravel(), [p_lo, p_hi])
    return np.clip((arr.astype(np.float32) - lo) / max(hi - lo, 1e-6) * 255.0, 0, 255).astype(np.uint8)


def render_pair(
    raw_dir: Path,
    sub_meta: dict,
    center_x: float,
    center_y: float,
    rot_deg: float,
    scale_p: float,
    m_p: np.ndarray,
    m_128: np.ndarray,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    sub = sub_meta["subject"]
    t1, a1 = read_nifti(raw_dir / f"{sub}_T1w.nii.gz")
    t2, a2 = read_nifti(raw_dir / f"{sub}_T2w.nii.gz")
    aff_diff = float(np.abs(a1 - a2).max())
    m_12 = np.linalg.inv(a2) @ a1

    z = sub_meta["z_slice"]
    cy_v = sub_meta["cy_v"]
    cx_v = sub_meta["cx_v"]
    r = sub_meta["r_vox"]
    tilt_deg = sub_meta["tilt_deg"]
    tilt_phi = sub_meta["tilt_phi"]

    t1_crop = t1[cy_v - r:cy_v + r, z, cx_v - r:cx_v + r]
    t1_p = cv2.resize(norm_u8(t1_crop), (PARENT_SIZE, PARENT_SIZE), interpolation=cv2.INTER_CUBIC)
    t1_p[~m_p] = 0

    t2_smooth = gaussian_filter(t2, sigma=0.70)
    vox_per_px = (2.0 * r) / float(PARENT_SIZE)
    x0_v = (cx_v - r) + (center_x + 0.5) * vox_per_px - 0.5
    y0_v = (cy_v - r) + (center_y + 0.5) * vox_per_px - 0.5
    gy, gx = np.mgrid[0:QUERY_SIZE, 0:QUERY_SIZE].astype(np.float64)
    u = gx - 63.5
    v = gy - 63.5
    rad_r = math.radians(rot_deg)
    dx_v = ((math.cos(rad_r) * u - math.sin(rad_r) * v) / scale_p) * vox_per_px
    dy_v = ((math.sin(rad_r) * u + math.cos(rad_r) * v) / scale_p) * vox_per_px
    dz_v = math.tan(math.radians(tilt_deg)) * (
        math.cos(math.radians(tilt_phi)) * dx_v + math.sin(math.radians(tilt_phi)) * dy_v
    )

    a0 = (y0_v + dy_v).ravel()
    a1_c = (z + dz_v).ravel()
    a2_c = (x0_v + dx_v).ravel()
    if aff_diff < 1e-3:
        coords = np.array([a0, a1_c, a2_c])
    else:
        coords = (m_12 @ np.vstack([a0, a1_c, a2_c, np.ones_like(a0)]))[:3]

    q_raw = map_coordinates(t2_smooth, coords, order=3, mode="constant", cval=0.0).reshape(QUERY_SIZE, QUERY_SIZE).astype(np.float32)
    q_raw = cv2.GaussianBlur(q_raw, (0, 0), 0.70)
    lo, hi = np.percentile(q_raw[m_128], [1.0, 99.3])
    q_n = np.clip((q_raw - lo) / max(hi - lo, 1e-6), 0.0, 1.0) * 255.0
    q_n = np.clip(q_n + rng.normal(0.0, 2.8, (QUERY_SIZE, QUERY_SIZE)), 0, 255)
    qu = q_n.astype(np.uint8)
    qu[~m_128] = 0
    return t1_p, qu


def reproduce_from_manifests(raw_dir: Path, task_dir: Path, out_dir: Path, seed: int) -> None:
    gt = json.loads((task_dir / "tests/gt.json").read_text(encoding="utf-8"))
    ref_ann = json.loads(
        (task_dir / "environment/assets/references/reference_annotations.json").read_text(encoding="utf-8")
    )["references"]
    prov = json.loads((task_dir / "authoring/provenance_and_baselines.json").read_text(encoding="utf-8"))
    by_role = {s["role"]: s for s in prov["subjects"]}

    for sub in ("environment/assets/references", "environment/assets/t1w", "environment/assets/t2w", "tests"):
        (out_dir / sub).mkdir(parents=True, exist_ok=True)

    m_p = circ_mask(PARENT_SIZE, 190.5)
    m_128 = circ_mask(QUERY_SIZE, 62.5)
    rng = np.random.default_rng(seed)

    for idx, (qfn, info) in enumerate(sorted(ref_ann.items()), 1):
        smeta = by_role[f"ref_{idx:02d}"]
        par, qry = render_pair(raw_dir, smeta, info["center_x"], info["center_y"], info["rotation_deg"], info["scale"], m_p, m_128, rng)
        Image.fromarray(par).save(out_dir / "environment/assets/references" / info["parent"], optimize=True)
        Image.fromarray(qry).save(out_dir / "environment/assets/references" / qfn, optimize=True)

    for qfn, entry in sorted(gt["matches"].items()):
        smeta = by_role[f"{qfn} -> {entry['parent']}"]
        par, qry = render_pair(raw_dir, smeta, entry["center_x"], entry["center_y"], entry["rotation_deg"], entry["scale"], m_p, m_128, rng)
        Image.fromarray(par).save(out_dir / "environment/assets/t1w" / entry["parent"], optimize=True)
        Image.fromarray(qry).save(out_dir / "environment/assets/t2w" / qfn, optimize=True)

    (out_dir / "environment/assets/references/reference_annotations.json").write_text(
        json.dumps({"references": ref_ann}, indent=2) + "\n", encoding="utf-8"
    )
    (out_dir / "tests/gt.json").write_text(json.dumps(gt, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Regenerate med-mri-t1-t2-oblique-001 assets and gt.json from OpenNeuro ds002330.")
    parser.add_argument("--raw-dir", type=Path, required=True, help="Directory with sub-XX_T1w.nii.gz and sub-XX_T2w.nii.gz")
    parser.add_argument("--task-dir", type=Path, required=True, help="Existing task directory with manifests")
    parser.add_argument("--out-dir", type=Path, required=True, help="Output directory")
    parser.add_argument("--seed", type=int, default=DEFAULT_NOISE_SEED, help="RNG seed for Gaussian sensor noise")
    args = parser.parse_args()
    reproduce_from_manifests(args.raw_dir, args.task_dir, args.out_dir, args.seed)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
