#!/usr/bin/env python3
"""Build geo-terrain-multisensor-001 (v4: 10-terrain 6-DOF 3D oblique perspective TRN via heightfield ray-marching)."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import map_coordinates

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
TESTS_DIR = TASK_DIR / "tests"
SOL_DIR = TASK_DIR / "solution"

# 10 highest-relief dendritic canyons & mountains (800-1923 m vertical relief, zero iconic craters/lakes/volcanoes)
SELECTED_SITES = [
    "Hells_Canyon",
    "Grand_Canyon",
    "Salmon_River",
    "Desolation_UT",
    "Guadalupe_Mts",
    "Marble_Canyon",
    "Bighorn_Canyon",
    "Gila_Canyon",
    "Canyonlands",
    "Bryce_Canyon",
]

Z_SCALE_M = 8.0   # Exact uniform elevation scale: Z_up = 8.0 * dem_u8 (covers 0..2040 m with zero clipping)
XY_SCALE_M = 30.0 # Copernicus GLO-30 horizontal spacing
IMG_SIZE = 192
FOCAL_PX = 260.0


def norm_u8(arr: np.ndarray) -> np.ndarray:
    a = np.nan_to_num(arr.astype(np.float32), nan=float(np.nanmedian(arr)))
    lo, hi = float(np.percentile(a, 1.0)), float(np.percentile(a, 99.0))
    return np.clip((a - lo) / max(hi - lo, 1e-4) * 255.0, 0, 255).astype(np.uint8)


def camera_basis(az_deg: float, tilt_deg: float, roll_deg: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    az, ti, ro = map(math.radians, (az_deg, tilt_deg, roll_deg))
    f = np.array([math.sin(ti) * math.cos(az), math.sin(ti) * math.sin(az), math.cos(ti)], dtype=np.float64)
    r0 = np.cross(f, np.array([0.0, 0.0, -1.0]))
    r0 /= np.linalg.norm(r0)
    d0 = np.cross(f, r0)
    d0 /= np.linalg.norm(d0)
    rc = math.cos(ro) * r0 + math.sin(ro) * d0
    dc = -math.sin(ro) * r0 + math.cos(ro) * d0
    return rc, dc, f


def raymarch_coords(
    z_grid: np.ndarray,
    cx: float,
    cy: float,
    az_deg: float,
    tilt_deg: float,
    roll_deg: float,
    slant_m: float,
    size: int = IMG_SIZE,
    fx: float = FOCAL_PX,
    n_steps: int = 128,
    n_bin: int = 8,
) -> tuple[np.ndarray | None, np.ndarray | None, np.ndarray | None]:
    rc, dc, f = camera_basis(az_deg, tilt_deg, roll_deg)
    zt = float(map_coordinates(z_grid, [[cy], [cx]], order=1, mode="nearest")[0])
    T = np.array([cx * XY_SCALE_M, cy * XY_SCALE_M, -zt], dtype=np.float64)
    C = T - slant_m * f
    c0 = (size - 1) / 2.0
    vv, uu = np.mgrid[0:size, 0:size].astype(np.float64)
    sc_f = fx * (size / float(IMG_SIZE))
    du = (uu - c0) / sc_f
    dv = (vv - c0) / sc_f
    dirs = f[None, None, :] + du[:, :, None] * rc[None, None, :] + dv[:, :, None] * dc[None, None, :]
    dirs /= np.linalg.norm(dirs, axis=-1, keepdims=True)
    dz = dirs[:, :, 2]
    if np.any(dz <= 0.08):
        return None, None, None
    z_max = float(z_grid.max())
    t_start = np.maximum(100.0, (-z_max - C[2]) / dz - 40.0)
    t_end = np.minimum(24000.0, (0.0 - C[2]) / dz + 40.0)
    dt = (t_end - t_start) / n_steps
    t_cur = t_start.copy()
    hit = np.zeros((size, size), dtype=bool)
    t_lo = t_start.copy()
    t_hi = t_end.copy()
    for _ in range(n_steps):
        px = (C[0] + t_cur * dirs[:, :, 0]) / XY_SCALE_M
        py = (C[1] + t_cur * dirs[:, :, 1]) / XY_SCALE_M
        z_ray = -(C[2] + t_cur * dz)
        h = map_coordinates(z_grid, [py, px], order=1, mode="nearest")
        below = (z_ray <= h) & (~hit)
        t_hi[below] = t_cur[below]
        t_lo[below] = np.maximum(t_start[below], t_cur[below] - dt[below])
        hit |= below
        t_cur += dt
    for _ in range(n_bin):
        tm = 0.5 * (t_lo + t_hi)
        px = (C[0] + tm * dirs[:, :, 0]) / XY_SCALE_M
        py = (C[1] + tm * dirs[:, :, 1]) / XY_SCALE_M
        z_ray = -(C[2] + tm * dz)
        h = map_coordinates(z_grid, [py, px], order=1, mode="nearest")
        below = z_ray <= h
        t_hi[below] = tm[below]
        t_lo[~below] = tm[~below]
    t_hit = 0.5 * (t_lo + t_hi)
    hx = (C[0] + t_hit * dirs[:, :, 0]) / XY_SCALE_M
    hy = (C[1] + t_hit * dirs[:, :, 1]) / XY_SCALE_M
    inb = hit & (hx >= 4.0) & (hx <= 507.0) & (hy >= 4.0) & (hy <= 507.0)
    return hx, hy, inb


def sample_valid_pose(
    rng: np.random.Generator,
    z_grid: np.ndarray,
    nx: np.ndarray,
    ny: np.ndarray,
    zh: np.ndarray,
    tex_u8: np.ndarray,
    other_xy: tuple[float, float] | None,
) -> tuple[dict[str, float], np.ndarray, float]:
    best = None
    for _ in range(500):
        cx = round(float(rng.uniform(145.0, 367.0)), 2)
        cy = round(float(rng.uniform(145.0, 367.0)), 2)
        if other_xy is not None and math.hypot(cx - other_xy[0], cy - other_xy[1]) < 100.0:
            continue
        az = round(float(rng.uniform(0.0, 360.0)), 1) % 360.0
        tilt = round(float(rng.uniform(32.0, 52.0)), 1)
        roll = round(float(rng.uniform(-45.0, 45.0)), 1)
        slant = round(float(rng.uniform(3600.0, 5400.0)), 1)

        # Quick 64x64 visibility + unoccluded-target + shading R2 check
        hx, hy, inb = raymarch_coords(z_grid, cx, cy, az, tilt, roll, slant, size=64, n_steps=64, n_bin=6)
        if hx is None or not bool(inb.all()):
            continue
        # Ensure target point (cx, cy) is unoccluded along optical axis!
        mid_x = 0.25 * (hx[31, 31] + hx[31, 32] + hx[32, 31] + hx[32, 32])
        mid_y = 0.25 * (hy[31, 31] + hy[31, 32] + hy[32, 31] + hy[32, 32])
        if math.hypot(mid_x - cx, mid_y - cy) > 0.75:
            continue
        # Evaluate radiative shading R2 on this 3D oblique view
        q_s = map_coordinates(tex_u8.astype(np.float32), [hy, hx], order=1, mode="nearest")
        q_hp = q_s - cv2.GaussianBlur(q_s, (0, 0), 12.0)
        nx_s = map_coordinates(nx, [hy, hx], order=1, mode="nearest")
        ny_s = map_coordinates(ny, [hy, hx], order=1, mode="nearest")
        zh_s = map_coordinates(zh, [hy, hx], order=1, mode="nearest")
        X = np.column_stack([np.ones(64 * 64), nx_s.ravel(), ny_s.ravel(), zh_s.ravel()])
        y = q_hp.ravel().astype(np.float64)
        y -= y.mean()
        yn = float(np.linalg.norm(y))
        if yn < 1e-6:
            continue
        Q, _ = np.linalg.qr(X)
        r2 = float(np.sum((Q.T @ (y / yn))[1:] ** 2))
        if r2 < 0.50:
            continue
        # Full 192x192 render check
        hx192, hy192, inb192 = raymarch_coords(z_grid, cx, cy, az, tilt, roll, slant, size=IMG_SIZE, n_steps=140, n_bin=8)
        if hx192 is None or not bool(inb192.all()):
            continue
        img192 = norm_u8(map_coordinates(tex_u8.astype(np.float32), [hy192, hx192], order=1, mode="nearest"))
        pose = {"cx": cx, "cy": cy, "azimuth_deg": az, "off_nadir_deg": tilt, "roll_deg": roll, "slant_range_m": slant}
        if best is None or r2 > best[2]:
            best = (pose, img192, r2)
        if r2 >= 0.66:
            return pose, img192, r2
    assert best is not None, "Failed to find valid unoccluded high-R2 3D oblique pose!"
    return best


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--raw-dir",
        type=Path,
        default=Path("/Users/niky/.gemini/antigravity/brain/c5e826e6-7b02-4d0f-98c3-5e892a20dad7/scratch/raw_data/geo_multisensor"),
    )
    args = parser.parse_args()

    meta = json.loads((args.raw_dir / "meta.json").read_text(encoding="utf-8"))
    for sub in ("dem", "tir", "swir"):
        d = ASSETS_DIR / sub
        d.mkdir(parents=True, exist_ok=True)
        for p in d.glob("*.png"):
            p.unlink()
    TESTS_DIR.mkdir(parents=True, exist_ok=True)
    SOL_DIR.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(202741)
    n = len(SELECTED_SITES)
    perm_d = rng.permutation(n)
    perm_t = rng.permutation(n)
    perm_s = rng.permutation(n)

    t_id_of = {int(perm_t[j]): f"T{j + 1:02d}" for j in range(n)}
    s_id_of = {int(perm_s[k]): f"S{k + 1:02d}" for k in range(n)}

    gt_terrains: dict[str, dict[str, object]] = {}
    provenance: dict[str, dict[str, object]] = {}

    for d_idx, site_idx in enumerate(perm_d):
        site = SELECTED_SITES[int(site_idx)]
        did = f"D{d_idx + 1:02d}"
        tid = t_id_of[int(site_idx)]
        sid = s_id_of[int(site_idx)]

        raw = np.load(args.raw_dir / f"{site}.npz")
        dem_m = np.nan_to_num(raw["dem"].astype(np.float32), nan=float(np.nanmedian(raw["dem"])))
        z_min = float(np.min(dem_m))
        dem_u8 = np.clip(np.round((dem_m - z_min) / Z_SCALE_M), 0, 255).astype(np.uint8)
        assert float(np.max(dem_m) - z_min) <= 255.0 * Z_SCALE_M, f"{site} elevation span exceeds 2040m!"
        z_grid = dem_u8.astype(np.float32) * Z_SCALE_M

        tir_u8 = norm_u8(raw["tir"])
        swir_u8 = norm_u8(raw["swir"])

        zs = cv2.GaussianBlur(dem_u8.astype(np.float32), (0, 0), 2.0)
        gy, gx = np.gradient(zs)
        sn = np.sqrt(gx ** 2 + gy ** 2 + 10.0 ** 2)
        nx, ny = -gx / sn, -gy / sn
        zh = (zs - cv2.GaussianBlur(zs, (0, 0), 40.0)) / (zs.std() + 1e-6)

        tp, tir_img, tr2 = sample_valid_pose(rng, z_grid, nx, ny, zh, tir_u8, None)
        sp, swir_img, sr2 = sample_valid_pose(rng, z_grid, nx, ny, zh, swir_u8, (tp["cx"], tp["cy"]))

        cv2.imwrite(str(ASSETS_DIR / "dem" / f"{did}.png"), dem_u8)
        cv2.imwrite(str(ASSETS_DIR / "tir" / f"{tid}.png"), tir_img)
        cv2.imwrite(str(ASSETS_DIR / "swir" / f"{sid}.png"), swir_img)

        gt_terrains[did] = {
            "tir_id": tid,
            "tir_cx": tp["cx"],
            "tir_cy": tp["cy"],
            "tir_azimuth_deg": tp["azimuth_deg"],
            "tir_off_nadir_deg": tp["off_nadir_deg"],
            "tir_roll_deg": tp["roll_deg"],
            "tir_slant_range_m": tp["slant_range_m"],
            "swir_id": sid,
            "swir_cx": sp["cx"],
            "swir_cy": sp["cy"],
            "swir_azimuth_deg": sp["azimuth_deg"],
            "swir_off_nadir_deg": sp["off_nadir_deg"],
            "swir_roll_deg": sp["roll_deg"],
            "swir_slant_range_m": sp["slant_range_m"],
        }
        provenance[did] = {
            "site_name": site,
            "z_min_m": round(z_min, 1),
            "z_span_m": round(float(np.max(dem_m) - z_min), 1),
            "tir_3d_r2": round(tr2, 3),
            "swir_3d_r2": round(sr2, 3),
            "tir_swir_sep_px": round(math.hypot(sp["cx"] - tp["cx"], sp["cy"] - tp["cy"]), 1),
            **meta[site],
        }
        print(
            f"{did} ({site:14s}): TIR={tid}@({tp['cx']:5.1f},{tp['cy']:5.1f}) az={tp['azimuth_deg']:5.1f} ti={tp['off_nadir_deg']:4.1f} ro={tp['roll_deg']:+5.1f} sl={tp['slant_range_m']:.0f} R2={tr2:.2f} | "
            f"SWIR={sid}@({sp['cx']:5.1f},{sp['cy']:5.1f}) az={sp['azimuth_deg']:5.1f} ti={sp['off_nadir_deg']:4.1f} ro={sp['roll_deg']:+5.1f} sl={sp['slant_range_m']:.0f} R2={sr2:.2f}"
        )

    gt_doc = {
        "task": "vle/geo-terrain-multisensor-001",
        "pos_tol_px": 6.0,
        "azimuth_tol_deg": 4.0,
        "off_nadir_tol_deg": 3.5,
        "roll_tol_deg": 3.5,
        "slant_range_tol_m": 250.0,
        "camera": {"img_size": IMG_SIZE, "focal_px": FOCAL_PX, "xy_scale_m": XY_SCALE_M, "z_scale_m": Z_SCALE_M},
        "terrains": {k: gt_terrains[k] for k in sorted(gt_terrains.keys())},
        "provenance": {k: provenance[k] for k in sorted(provenance.keys())},
    }
    (TESTS_DIR / "gt.json").write_text(json.dumps(gt_doc, indent=2) + "\n", encoding="utf-8")

    oracle_json = json.dumps({"terrains": gt_doc["terrains"]}, indent=2)
    solve_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'workspace="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'mkdir -p "$workspace"\n'
        'cat <<\'EOF\' > "$workspace/answer.json"\n'
        f"{oracle_json}\n"
        "EOF\n"
    )
    solve_path = SOL_DIR / "solve.sh"
    solve_path.write_text(solve_sh, encoding="utf-8")
    solve_path.chmod(solve_path.stat().st_mode | 0o111)
    print("Built geo-terrain-multisensor-001 v4 (10 terrains, 6-DOF 3D oblique perspective TRN).")


if __name__ == "__main__":
    main()
