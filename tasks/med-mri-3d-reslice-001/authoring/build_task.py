#!/usr/bin/env python3
"""Build vle/med-mri-3d-reslice-001 v2: 4-patient 7-DOF Sim(3) + chirality oblique MRI inversion."""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import tempfile
from pathlib import Path

import cv2
import nibabel as nib
import numpy as np
from scipy.ndimage import binary_dilation, binary_fill_holes, map_coordinates
from scipy.optimize import minimize

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
VOLUMES_DIR = ASSETS_DIR / "volumes"
QUERIES_DIR = ASSETS_DIR / "queries"
TESTS_DIR = TASK_DIR / "tests"

DEFAULT_RAW_DIR = Path(
    "/Users/niky/.gemini/antigravity/brain/c5e826e6-7b02-4d0f-98c3-5e892a20dad7/scratch/raw_data/mri_ds000221"
)

PATIENTS = [
    ("P01", "sub-010005"),
    ("P02", "sub-010022"),
    ("P03", "sub-010023"),
    ("P04", "sub-010024"),
]


def nmi_fast(a: np.ndarray, b: np.ndarray, bins: int = 24) -> float:
    a = np.asarray(a, dtype=np.float32)
    b = np.asarray(b, dtype=np.float32)
    amin, amax = float(a.min()), float(a.max())
    bmin, bmax = float(b.min()), float(b.max())
    if amax - amin < 1e-5 or bmax - bmin < 1e-5:
        return 1.0
    ai = np.clip(((a - amin) / (amax - amin) * (bins - 1e-4)).astype(np.int32), 0, bins - 1)
    bi = np.clip(((b - bmin) / (bmax - bmin) * (bins - 1e-4)).astype(np.int32), 0, bins - 1)
    joint = np.bincount(ai * bins + bi, minlength=bins * bins).reshape(bins, bins).astype(np.float64)
    total = joint.sum()
    if total <= 0:
        return 1.0
    p = joint / total
    px = p.sum(axis=1)
    py = p.sum(axis=0)
    nz = p > 0
    hx = -np.sum(px[px > 0] * np.log(px[px > 0]))
    hy = -np.sum(py[py > 0] * np.log(py[py > 0]))
    hxy = -np.sum(p[nz] * np.log(p[nz]))
    return float((hx + hy) / hxy) if hxy > 1e-9 else 1.0


def rot_mat(rx: float, ry: float, rz: float) -> np.ndarray:
    cx_, sx_ = math.cos(rx), math.sin(rx)
    cy_, sy_ = math.cos(ry), math.sin(ry)
    cz_, sz_ = math.cos(rz), math.sin(rz)
    rx_m = np.array([[1, 0, 0], [0, cx_, -sx_], [0, sx_, cx_]], dtype=np.float32)
    ry_m = np.array([[cy_, 0, sy_], [0, 1, 0], [-sy_, 0, cy_]], dtype=np.float32)
    rz_m = np.array([[cz_, -sz_, 0], [sz_, cz_, 0], [0, 0, 1]], dtype=np.float32)
    return rz_m @ ry_m @ rx_m


def basis_from_normal_roll(n: np.ndarray, roll_rad: float, mirrored: bool) -> tuple[np.ndarray, np.ndarray]:
    n = np.asarray(n, dtype=np.float64)
    n = n / np.linalg.norm(n)
    ref = np.array([0.0, 0.0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    u0 = np.cross(ref, n)
    u0 /= np.linalg.norm(u0)
    v0 = np.cross(n, u0)
    c, s = math.cos(roll_rad), math.sin(roll_rad)
    u = c * u0 + s * v0
    v = -s * u0 + c * v0
    if mirrored:
        u = -u
    return u, v


def sample_oblique_slice(vol_zyx: np.ndarray, c_xyz: np.ndarray, u_xyz: np.ndarray, v_xyz: np.ndarray, scale: float, size: int = 96, order: int = 3) -> np.ndarray:
    half = (size - 1) / 2.0
    xs = (np.arange(size, dtype=np.float32) - half) * float(scale)
    ys = (np.arange(size, dtype=np.float32) - half) * float(scale)
    px, py = np.meshgrid(xs, ys, indexing="xy")
    X = c_xyz[0] + px * u_xyz[0] + py * v_xyz[0]
    Y = c_xyz[1] + px * u_xyz[1] + py * v_xyz[1]
    Z = c_xyz[2] + px * u_xyz[2] + py * v_xyz[2]
    return map_coordinates(vol_zyx, [Z, Y, X], order=order, mode="constant", cval=0.0)


def find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def process_subject(raw_dir: Path, pid: str, sid: str, ffmpeg: str) -> dict:
    t1_img = nib.as_closest_canonical(nib.load(str(raw_dir / f"{sid}_T1w.nii.gz")))
    t2_img = nib.as_closest_canonical(nib.load(str(raw_dir / f"{sid}_T2w.nii.gz")))
    t1 = np.asarray(t1_img.get_fdata(), dtype=np.float32)
    t2 = np.asarray(t2_img.get_fdata(), dtype=np.float32)

    # Locate true superior skull crown from clean-background T2w
    t2_nz = np.where(t2 > float(np.percentile(t2[t2 > 0], 50)))
    z_top = int(t2_nz[2].max())
    y_mid = int(round(0.5 * (int(t2_nz[1].min()) + int(t2_nz[1].max()))))
    W_X, H_Y, D_Z = 176, 208, 80
    x0 = 0
    y0 = max(0, min(t1.shape[1] - H_Y, y_mid - H_Y // 2))
    # Strictly superior 80mm intracranial slab (above orbits/eyes)
    z0 = max(0, min(t1.shape[2] - D_Z, z_top - D_Z))
    t1_crop = t1[x0:x0 + W_X, y0:y0 + H_Y, z0:z0 + D_Z].copy()

    # Sample T2w into T1w crop via physical RAS affines
    M = np.linalg.inv(t2_img.affine) @ t1_img.affine
    gx, gy, gz = np.meshgrid(
        np.arange(x0, x0 + W_X, dtype=np.float32),
        np.arange(y0, y0 + H_Y, dtype=np.float32),
        np.arange(z0, z0 + D_Z, dtype=np.float32),
        indexing="ij",
    )
    t2_crop = map_coordinates(
        t2,
        [
            M[0, 0] * gx + M[0, 1] * gy + M[0, 2] * gz + M[0, 3],
            M[1, 0] * gx + M[1, 1] * gy + M[1, 2] * gz + M[1, 3],
            M[2, 0] * gx + M[2, 1] * gy + M[2, 2] * gz + M[2, 3],
        ],
        order=1,
        mode="constant",
        cval=0.0,
    )

    # Refine subtle inter-scan head motion between T1w and T2w via 6-DOF 3D NMI
    sub_x = np.arange(16, W_X - 16, 3, dtype=np.float32)
    sub_y = np.arange(16, H_Y - 16, 3, dtype=np.float32)
    sub_z = np.arange(6, D_Z - 6, 3, dtype=np.float32)
    sx, sy, sz = np.meshgrid(sub_x, sub_y, sub_z, indexing="ij")
    t2_sub = t2_crop[16:W_X - 16:3, 16:H_Y - 16:3, 6:D_Z - 6:3]
    t1_sub = t1_crop[16:W_X - 16:3, 16:H_Y - 16:3, 6:D_Z - 6:3]
    bmask = t2_sub > float(np.percentile(t2_sub[t2_sub > 0], 25))
    t1_vals = t1_sub[bmask]
    ctr = np.array([(W_X - 1) / 2.0, (H_Y - 1) / 2.0, (D_Z - 1) / 2.0], dtype=np.float32)
    pts = np.stack([sx[bmask] - ctr[0], sy[bmask] - ctr[1], sz[bmask] - ctr[2]], axis=0)

    def loss_align(params: np.ndarray) -> float:
        tx, ty, tz, rx, ry, rz = params
        R = rot_mat(float(rx), float(ry), float(rz))
        q = R @ pts
        c_ = np.stack([q[0] + ctr[0] + tx, q[1] + ctr[1] + ty, q[2] + ctr[2] + tz], axis=0)
        t2_vals = map_coordinates(t2_crop, c_, order=1, mode="constant", cval=0.0)
        return -nmi_fast(t1_vals, t2_vals, bins=24)

    nmi0 = -loss_align(np.zeros(6))
    res = minimize(loss_align, np.zeros(6), method="Powell", options={"xtol": 1e-3, "ftol": 1e-4, "maxiter": 4})
    tx, ty, tz, rx, ry, rz = [float(v) for v in res.x]
    print(f"[{pid}={sid}] crop z=[{z0},{z0+D_Z}) | rigid NMI {nmi0:.4f}->{(-res.fun):.4f} | t=({tx:.2f},{ty:.2f},{tz:.2f})mm")

    R = rot_mat(rx, ry, rz)
    ax, ay, az = np.meshgrid(
        np.arange(W_X, dtype=np.float32) - ctr[0],
        np.arange(H_Y, dtype=np.float32) - ctr[1],
        np.arange(D_Z, dtype=np.float32) - ctr[2],
        indexing="ij",
    )
    t2_aligned = map_coordinates(
        t2_crop,
        [
            R[0, 0] * ax + R[0, 1] * ay + R[0, 2] * az + ctr[0] + tx,
            R[1, 0] * ax + R[1, 1] * ay + R[1, 2] * az + ctr[1] + ty,
            R[2, 0] * ax + R[2, 1] * ay + R[2, 2] * az + ctr[2] + tz,
        ],
        order=3,
        mode="constant",
        cval=0.0,
    )
    t2_aligned = np.clip(t2_aligned, 0.0, None)

    vol_t1 = np.transpose(t1_crop[:, ::-1, :], (2, 1, 0)).copy()
    vol_t2 = np.transpose(t2_aligned[:, ::-1, :], (2, 1, 0)).copy()

    # Clean MP2RAGE background air-noise suppression strictly outside head contour
    t2_pos = vol_t2[vol_t2 > 0]
    thr_head = float(np.percentile(t2_pos, 35))
    head_mask = np.zeros_like(vol_t2, dtype=bool)
    for z in range(D_Z):
        m = vol_t2[z] > thr_head
        if m.sum() < 200 and z > 0:
            m = head_mask[z - 1].copy()
        else:
            m = binary_fill_holes(m)
            m = binary_dilation(m, iterations=4)
        head_mask[z] = m
    # Fill z=0 from z=1 if inter-scan tz shifted z=0 out
    if head_mask[0].sum() < 200:
        head_mask[0] = head_mask[1]
    vol_t1_clean = np.where(head_mask, vol_t1, 0.0)

    p995_1 = float(np.percentile(vol_t1_clean[head_mask], 99.5))
    p995_2 = float(np.percentile(vol_t2[head_mask], 99.5))
    vol_t1_u8 = np.clip(vol_t1_clean / max(p995_1, 1e-6) * 255.0, 0, 255).astype(np.uint8)
    vol_t2_f = np.clip(vol_t2 / max(p995_2, 1e-6) * 255.0, 0, 255).astype(np.float32)

    mp4_path = VOLUMES_DIR / f"{pid}.mp4"
    with tempfile.TemporaryDirectory(prefix=f"mri3d_{pid}_") as tmp:
        tdir = Path(tmp)
        for z in range(D_Z):
            cv2.imwrite(str(tdir / f"f_{z:03d}.png"), vol_t1_u8[z])
        subprocess.run(
            [
                ffmpeg, "-y", "-framerate", "10",
                "-i", str(tdir / "f_%03d.png"),
                "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-an",
                "-map_metadata", "-1", "-fflags", "+bitexact",
                str(mp4_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    print(f"  Wrote {mp4_path.name} ({mp4_path.stat().st_size / 1024:.1f} KiB)")

    zz, yy, xx = np.where(head_mask)
    bbox_ctr = np.array([
        0.5 * (float(xx.min()) + float(xx.max())),
        0.5 * (float(yy.min()) + float(yy.max())),
        0.5 * (float(zz.min()) + float(zz.max())),
    ], dtype=np.float64)
    return {
        "pid": pid,
        "sid": sid,
        "vol_t2": vol_t2_f,
        "ctr": bbox_ctr,
        "crop_ras_origin": [x0, y0, z0],
        "rigid_t_mm": [round(tx, 4), round(ty, 4), round(tz, 4)],
        "rigid_rot_deg": [round(math.degrees(rx), 4), round(math.degrees(ry), 4), round(math.degrees(rz), 4)],
    }


def build(raw_dir: Path) -> None:
    # Remove old single-patient video if present
    old_mp4 = ASSETS_DIR / "t1_axial.mp4"
    if old_mp4.exists():
        old_mp4.unlink()
    if QUERIES_DIR.exists():
        for f in QUERIES_DIR.glob("*.png"):
            f.unlink()
    VOLUMES_DIR.mkdir(parents=True, exist_ok=True)
    QUERIES_DIR.mkdir(parents=True, exist_ok=True)
    TESTS_DIR.mkdir(parents=True, exist_ok=True)

    ffmpeg = find_ffmpeg()
    subj_data = {}
    patients_meta = {}
    for pid, sid in PATIENTS:
        info = process_subject(raw_dir, pid, sid, ffmpeg)
        subj_data[pid] = info
        patients_meta[pid] = {
            "openneuro_subject": sid,
            "crop_ras_origin": info["crop_ras_origin"],
            "interscan_t2_to_t1_rigid": {
                "translation_mm": info["rigid_t_mm"],
                "rotation_deg": info["rigid_rot_deg"],
            },
        }

    # Generate 12 shuffled oblique T2w queries (3 per patient), 7-DOF Sim(3) + chirality!
    rng = np.random.default_rng(20261229)
    assignments = ["P01"] * 3 + ["P02"] * 3 + ["P03"] * 3 + ["P04"] * 3
    rng.shuffle(assignments)
    mirrored_flags = [False] * 6 + [True] * 6
    rng.shuffle(mirrored_flags)

    size = 96
    rad = 45.0
    yy_q, xx_q = np.mgrid[0:size, 0:size]
    circ_mask = ((xx_q - 47.5) ** 2 + (yy_q - 47.5) ** 2) <= rad ** 2

    gt_slices: dict[str, dict] = {}
    for qi in range(12):
        qid = f"Q{qi + 1:02d}"
        pid = str(assignments[qi])
        mirrored = bool(mirrored_flags[qi])
        info = subj_data[pid]
        ctr = info["ctr"]

        tilt = math.radians(rng.uniform(30.0, 88.0))
        azim = math.radians(qi * 30.0 + rng.uniform(-12.0, 12.0))
        sign_z = 1.0 if (qi % 2 == 0) else -1.0
        n = np.array(
            [
                math.sin(tilt) * math.cos(azim),
                math.sin(tilt) * math.sin(azim),
                sign_z * math.cos(tilt),
            ],
            dtype=np.float64,
        )
        n /= np.linalg.norm(n)
        roll = rng.uniform(0.0, 2.0 * math.pi)
        u, v = basis_from_normal_roll(n, roll, mirrored=mirrored)
        scale = round(float(rng.uniform(0.82, 1.18)), 4)

        d = rng.uniform(-10.0, 10.0)
        du = rng.uniform(-8.0, 8.0)
        dv = rng.uniform(-8.0, 8.0)
        c = ctr + d * n + du * u + dv * v
        c[0] = float(np.clip(c[0], 58.0, 118.0))
        c[1] = float(np.clip(c[1], 70.0, 138.0))
        c[2] = float(np.clip(c[2], 32.0, 48.0))

        sl = sample_oblique_slice(info["vol_t2"], c, u, v, scale=scale, size=size, order=3)
        vals = sl[circ_mask]
        p99 = float(np.percentile(vals, 99.2))
        sl_u8 = np.clip(sl / max(p99, 1e-6) * 255.0, 0, 255).astype(np.uint8)
        sl_u8[~circ_mask] = 0
        cv2.imwrite(str(QUERIES_DIR / f"{qid}.png"), sl_u8)

        gt_slices[qid] = {
            "patient_id": pid,
            "center": [round(float(val), 4) for val in c],
            "u": [round(float(val), 6) for val in u],
            "v": [round(float(val), 6) for val in v],
            "scale_mm_per_px": scale,
            "mirrored_chirality": mirrored,
            "tilt_from_axial_deg": round(math.degrees(math.acos(abs(float(n[2])))), 2),
        }

    gt_obj = {
        "task": "vle/med-mri-3d-reslice-001",
        "source_dataset": "OpenNeuro ds000221 (4 subjects, ses-01, CC0-1.0)",
        "volume_shape_zyx": [80, 208, 176],
        "voxel_spacing_mm": [1.0, 1.0, 1.0],
        "patients": patients_meta,
        "center_tol_mm": 3.0,
        "angle_tol_deg": 4.0,
        "scale_tol_mm_per_px": 0.04,
        "slices": gt_slices,
    }
    (TESTS_DIR / "gt.json").write_text(json.dumps(gt_obj, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {TESTS_DIR / 'gt.json'} with 4 patients and 12 shuffled 7-DOF Sim(3) oblique T2w slices.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    args = parser.parse_args()
    build(args.raw_dir)
