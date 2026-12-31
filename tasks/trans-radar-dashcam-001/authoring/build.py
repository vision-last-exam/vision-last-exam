#!/usr/bin/env python3
"""Deterministic asset & ground-truth builder for trans-radar-dashcam-001.

Source: University of Toronto ASRL Boreas Dataset (`boreas-2021-03-30-14-23`, CC-BY-4.0),
public AWS Open Data bucket `https://boreas.s3.amazonaws.com/boreas-2021-03-30-14-23/`.

Pipeline (reproducible from downloaded Boreas sequence directory):
1. Select 12 curated, visually verified, spatially non-overlapping locations
   (minimum pairwise Euclidean separation 187.6 m > 2 * 75.0 m = 150.0 m; zero
   pedestrians/faces; Boreas-anonymized license plates; zero street-name signs).
2. Extract rigid roof-mount extrinsics T_radar_camera = T_radar_lidar @ inv(T_camera_lidar)
   and front camera intrinsics P_camera from official `calib/` files.
3. For each scene, concatenate 3 consecutive 4 Hz Navtech CIR204-H polar radar scans
   (scan[idx-1], scan[idx], scan[idx+1]) into one continuous chronological ray stream,
   slice a 360-deg window starting at an independent deterministic-random azimuth
   `phi_seam_deg` with a 4-ray (3.6 deg) cosine-linear overlap feather across the wrap
   (completely eliminating any az=0 sweep discontinuity), deskew every pixel to the
   exact camera shutter timestamp via 3 fixed-point iterations against 4 Hz Applanix
   POS LV RTK-GNSS/INS SE(2) poses (`radar_poses.csv`), and sample natively in polar
   coordinates at an independent uniform-stratified random azimuth `heading_deg` in
   [0, 360) before Cartesian projection (zero post-Cartesian rotation resampling).
4. Crop the vehicle hood from the bottom of each 2448x2048 camera image (retaining full
   horizontal FOV 80.72 deg at 2448x1776), resize to 960x696 lossless PNG, and strip all
   ancillary metadata chunks.
5. Independently permute camera IDs (`cam_01..cam_12`) and radar IDs (`radar_01..radar_12`),
   write `tests/gt.json`, `solution/solve.sh`, and `authoring/pool_manifest.json`.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import struct
from pathlib import Path
import cv2
import numpy as np


TASK_ID = "trans-radar-dashcam-001"
SEQ_NAME = "boreas-2021-03-30-14-23"
SEED = 20261231
RADAR_SIZE = 512
MAX_RANGE_M = 75.0
RADAR_BIN_RES_M = 0.0596
CAM_W_RAW = 2448
CAM_H_CROP = 1776
CAM_OUT_W = 960
CAM_OUT_H = 696
HEADING_TOL_DEG = 12.0

# 12 curated non-overlapping locations (min pairwise distance 187.6 m > 150 m)
SELECTED_RADAR_INDICES = [
    277,   # Parking plaza diagonal turn (parked car rows right, building left)
    4377,  # Multi-lane intersection left turn (pine grove left, crossroad right)
    721,   # Major 4-way urban intersection (6-story L-shaped brick building right, 2 white sedans)
    3647,  # 6-lane urban canyon (tall apartment slab wall left, 4 vehicles ahead/right)
    1201,  # Wide diagonal T-intersection left turn (diagonal crosswalk, multi-lane road right)
    3221,  # Right-curving arterial (large evergreen/house left, commercial side opening right)
    2993,  # Sweeping curved townhouse avenue (continuous building arc right, 3 parked cars left)
    1647,  # Sharp residential curve (side-street + parked cars right, corner house left)
    1778,  # Wide 4-way zebra crosswalk intersection (diagonal corner lot upper-right, house row left)
    2687,  # Left-bending residential curve (orange car right, flanking brick houses)
    2406,  # Oblique 3-way T-junction looking straight across perpendicular cross-street
    2264,  # Tight horseshoe residential turn (3 parked cars curving front-left, white van right)
]


def load_poses(csv_path: Path) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    rows = []
    with csv_path.open("r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append((int(r["GPSTime"]), float(r["easting"]), float(r["northing"]), float(r["heading"])))
    t = np.array([x[0] for x in rows], dtype=np.float64)
    e = np.array([x[1] for x in rows], dtype=np.float64)
    n = np.array([x[2] for x in rows], dtype=np.float64)
    h = np.unwrap(np.array([x[3] for x in rows], dtype=np.float64))
    return t, e, n, h


def load_feathered_stream(src_dir: Path, rt: np.ndarray, idx: int, t_ref: float, phi_seam_deg: float):
    ts_list, az_list, fft_list = [], [], []
    for off in (-1, 0, 1):
        raw = cv2.imread(str(src_dir / "radar" / f"{int(rt[idx + off])}.png"), cv2.IMREAD_UNCHANGED)
        if raw is None:
            raise FileNotFoundError(f"Missing radar PNG for idx={idx + off} (t={int(rt[idx + off])})")
        ts = raw[:, :8].copy().view(np.int64).squeeze().astype(np.float64)
        enc = raw[:, 8:10].copy().view(np.uint16).squeeze().astype(np.float64)
        az = enc * (2.0 * math.pi / 5600.0)
        fft = raw[:, 11:].astype(np.float32) / 255.0
        ts_list.append(ts)
        az_list.append(az)
        fft_list.append(fft)
    ts_all = np.concatenate(ts_list)
    az_all = np.concatenate(az_list)
    fft_all = np.vstack(fft_list)
    az_unw = np.unwrap(az_all)

    phi = math.radians(phi_seam_deg % 360.0)
    best_win = None
    best_dt = 1e18
    for k in range(-1, 4):
        s = phi + 2.0 * math.pi * k
        if s < az_unw[0] + 0.1 or s + 2.0 * math.pi > az_unw[-1] - 0.1:
            continue
        i0 = int(np.searchsorted(az_unw, s))
        i1 = int(np.searchsorted(az_unw, s + 2.0 * math.pi))
        if i1 - i0 < 380:
            continue
        t_mid = 0.5 * (ts_all[i0] + ts_all[i1 - 1])
        if abs(t_mid - t_ref) < best_dt:
            best_dt = abs(t_mid - t_ref)
            best_win = (i0, i1)
    if best_win is None:
        raise RuntimeError(f"Could not locate continuous 360-deg radar window for idx={idx}")
    i0, i1 = best_win
    w_ts = ts_all[i0:i1].copy()
    w_az = az_all[i0:i1].copy()
    w_fft = fft_all[i0:i1].copy()

    # Smooth 4-ray (3.6 deg) cross-fade across independent random phi_seam wrap
    pad = 4
    for m in range(pad):
        alpha = (m + 0.5) / (2.0 * pad)
        w_fft[m] = (0.5 + alpha) * fft_all[i0 + m] + (0.5 - alpha) * fft_all[i1 + m]
        w_fft[-(m + 1)] = (0.5 + alpha) * fft_all[i1 - 1 - m] + (0.5 - alpha) * fft_all[i0 - 1 - m]
    return w_ts, w_az, w_fft, best_dt / 1e6


def render_radar_bev(
    src_dir: Path,
    rt: np.ndarray,
    re: np.ndarray,
    rn: np.ndarray,
    rh: np.ndarray,
    cam_az_in_radar: float,
    idx: int,
    t_ref: float,
    rot_deg: float,
    phi_seam_deg: float,
) -> tuple[np.ndarray, float]:
    ts, az_rays, fft, mid_dt_s = load_feathered_stream(src_dir, rt, idx, t_ref, phi_seam_deg)
    phi_rad = math.radians(phi_seam_deg % 360.0)
    az_rel = np.mod(az_rays - phi_rad, 2.0 * math.pi)
    order = np.argsort(az_rel)
    az_s, ts_s, fft_s = az_rel[order], ts[order], fft[order]
    az_pad = np.concatenate([[az_s[-1] - 2.0 * math.pi], az_s, [az_s[0] + 2.0 * math.pi]])
    ts_pad = np.concatenate([[ts_s[-1]], ts_s, [ts_s[0]]])
    fft_pad = np.vstack([fft_s[-1:], fft_s, fft_s[:1]])

    c = (RADAR_SIZE - 1) / 2.0
    yy, xx = np.mgrid[0:RADAR_SIZE, 0:RADAR_SIZE].astype(np.float64)
    u_img = (c - yy) * (MAX_RANGE_M / c)
    r_img = (xx - c) * (MAX_RANGE_M / c)
    rad_m = np.hypot(u_img, r_img)
    mask = rad_m <= MAX_RANGE_M

    # Native polar-space rotation so heading_deg = rot_deg CW from image UP aligns exact camera optical axis
    rot_rad = math.radians(rot_deg) - cam_az_in_radar
    cr, sr = math.cos(rot_rad), math.sin(rot_rad)
    Xr = u_img * cr + r_img * sr
    Yr = -u_img * sr + r_img * cr

    # Exact SE(2) motion deskewing via 4 Hz Applanix radar_poses (Z-vertical, zero gimbal lock)
    e_ref = float(np.interp(t_ref, rt, re))
    n_ref = float(np.interp(t_ref, rt, rn))
    h_ref = float(np.interp(t_ref, rt, rh))
    ch0, sh0 = math.cos(h_ref), math.sin(h_ref)
    Ep = e_ref + Xr * ch0 + Yr * sh0
    Np = n_ref + Xr * sh0 - Yr * ch0

    az_est = np.mod(np.arctan2(Yr, Xr), 2.0 * math.pi)
    for _ in range(3):
        az_rel_est = np.mod(az_est - phi_rad, 2.0 * math.pi)
        idx_hi = np.clip(np.searchsorted(az_pad, az_rel_est), 1, len(az_pad) - 1)
        d0 = np.abs(az_rel_est - az_pad[idx_hi - 1])
        d1 = np.abs(az_pad[idx_hi] - az_rel_est)
        t_ray = np.where(d0 <= d1, ts_pad[idx_hi - 1], ts_pad[idx_hi])
        er = np.interp(t_ray, rt, re)
        nr = np.interp(t_ray, rt, rn)
        hr = np.interp(t_ray, rt, rh)
        dE = Ep - er
        dN = Np - nr
        chr_, shr_ = np.cos(hr), np.sin(hr)
        X_ray = dE * chr_ + dN * shr_
        Y_ray = dE * shr_ - dN * chr_
        az_est = np.mod(np.arctan2(Y_ray, X_ray), 2.0 * math.pi)
    rng_ray = np.hypot(X_ray, Y_ray)

    az_rel_final = np.mod(az_est - phi_rad, 2.0 * math.pi)
    az_f = np.interp(az_rel_final, az_pad, np.arange(len(az_pad), dtype=np.float64)).astype(np.float32)
    rng_f = (rng_ray / RADAR_BIN_RES_M - 0.5).astype(np.float32)
    img = cv2.remap(fft_pad, rng_f, az_f, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0)

    disp = np.log1p(10.0 * np.clip(img, 0.0, 1.0))
    ring = (rad_m >= 3.0) & mask
    lo, hi = np.percentile(disp[ring], [5.0, 99.6])
    disp = np.clip((disp - lo) / max(hi - lo, 1e-6), 0.0, 1.0)
    edge_alpha = np.clip((MAX_RANGE_M - rad_m) / 1.0, 0.0, 1.0)
    u8 = np.clip(np.round(disp * edge_alpha * 255.0), 0, 255).astype(np.uint8)
    return u8, mid_dt_s


def assert_clean_png(path: Path) -> None:
    raw = path.read_bytes()
    assert raw.startswith(b"\x89PNG\r\n\x1a\n"), f"Not a PNG: {path}"
    pos = 8
    forbidden = {b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"}
    while pos + 8 <= len(raw):
        length, ctype = struct.unpack(">I4s", raw[pos : pos + 8])
        assert ctype not in forbidden, f"Forbidden PNG metadata chunk {ctype!r} in {path}"
        pos += 12 + length


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(src_dir: Path, task_dir: Path, qa_out: Path | None) -> None:
    T_rad_lid = np.loadtxt(src_dir / "calib" / "T_radar_lidar.txt")
    T_cam_lid = np.loadtxt(src_dir / "calib" / "T_camera_lidar.txt")
    T_rad_cam = T_rad_lid @ np.linalg.inv(T_cam_lid)
    P_cam = np.loadtxt(src_dir / "calib" / "P_camera.txt")
    fx = float(P_cam[0, 0])
    hfov_deg = math.degrees(2.0 * math.atan((CAM_W_RAW / 2.0) / fx))
    fwd_rad = T_rad_cam[:3, 2]
    cam_az_in_radar = math.atan2(float(fwd_rad[1]), float(fwd_rad[0]))

    rt, re, rn, rh = load_poses(src_dir / "applanix" / "radar_poses.csv")
    ct, _, _, _ = load_poses(src_dir / "applanix" / "camera_poses.csv")

    # Verify strict pairwise spatial separation >= 180 m (> 2 * 75 m = 150 m)
    pts = np.array([[re[i], rn[i]] for i in SELECTED_RADAR_INDICES])
    dmat = np.hypot(pts[:, None, 0] - pts[None, :, 0], pts[:, None, 1] - pts[None, :, 1])
    np.fill_diagonal(dmat, 1e9)
    min_sep_m = float(dmat.min())
    assert min_sep_m >= 180.0, f"Scenes overlap! min_sep={min_sep_m:.1f} m"

    rng = np.random.default_rng(SEED)
    n = len(SELECTED_RADAR_INDICES)

    # Independent random permutations for camera IDs and radar IDs (ensuring zero fixed-index alignment)
    cam_order = list(rng.permutation(n))
    rad_order = list(rng.permutation(n))
    while any(cam_order[k] == rad_order[k] for k in range(n)):
        rad_order = list(rng.permutation(n))

    # Stratified-uniform headings over 360 deg + independent random sweep-seam azimuths
    headings_raw = [round(float((k * (360.0 / n) + rng.uniform(2.0, 28.0)) % 360.0), 2) for k in range(n)]
    rng.shuffle(headings_raw)
    seams_raw = [round(float(rng.uniform(0.0, 360.0)), 2) for _ in range(n)]

    cam_dir = task_dir / "environment" / "assets" / "cam"
    rad_dir = task_dir / "environment" / "assets" / "radar"
    cam_dir.mkdir(parents=True, exist_ok=True)
    rad_dir.mkdir(parents=True, exist_ok=True)
    for old in list(cam_dir.glob("*.png")) + list(rad_dir.glob("*.png")):
        old.unlink()

    scene_to_cam_id = {int(scene_i): f"cam_{slot + 1:02d}" for slot, scene_i in enumerate(cam_order)}
    scene_to_rad_id = {int(scene_i): f"radar_{slot + 1:02d}" for slot, scene_i in enumerate(rad_order)}

    alignments = {}
    manifest_items = []
    qa_tiles = []

    for scene_i, r_idx in enumerate(SELECTED_RADAR_INDICES):
        r_t = int(rt[r_idx])
        c_i = int(np.argmin(np.abs(ct - r_t)))
        c_t = int(ct[c_i])
        dt_cam_rad_ms = (c_t - r_t) / 1e3

        cam_id = scene_to_cam_id[scene_i]
        rad_id = scene_to_rad_id[scene_i]
        hdg_deg = headings_raw[scene_i]
        seam_deg = seams_raw[scene_i]

        cam_raw = cv2.imread(str(src_dir / "camera" / f"{c_t}.png"), cv2.IMREAD_COLOR)
        if cam_raw is None:
            raise FileNotFoundError(f"Missing camera PNG: {c_t}.png")
        cam_img = cv2.resize(cam_raw[:CAM_H_CROP, :, :], (CAM_OUT_W, CAM_OUT_H), interpolation=cv2.INTER_AREA)
        rad_img, mid_dt_s = render_radar_bev(src_dir, rt, re, rn, rh, cam_az_in_radar, r_idx, float(c_t), hdg_deg, seam_deg)

        cam_path = cam_dir / f"{cam_id}.png"
        rad_path = rad_dir / f"{rad_id}.png"
        cv2.imwrite(str(cam_path), cam_img, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        cv2.imwrite(str(rad_path), rad_img, [cv2.IMWRITE_PNG_COMPRESSION, 9])
        assert_clean_png(cam_path)
        assert_clean_png(rad_path)

        alignments[cam_id] = {
            "radar_id": rad_id,
            "heading_deg": hdg_deg,
        }
        manifest_items.append(
            {
                "scene_slot": scene_i,
                "cam_id": cam_id,
                "radar_id": rad_id,
                "heading_deg": hdg_deg,
                "phi_seam_deg": seam_deg,
                "boreas_sequence": SEQ_NAME,
                "radar_pose_index": r_idx,
                "radar_timestamp_us": r_t,
                "camera_timestamp_us": c_t,
                "cam_to_radar_mid_dt_ms": round(dt_cam_rad_ms, 2),
                "window_mid_dt_ms": round(mid_dt_s * 1e3, 2),
                "easting_m": round(float(re[r_idx]), 3),
                "northing_m": round(float(rn[r_idx]), 3),
                "cam_sha256": sha256_file(cam_path),
                "radar_sha256": sha256_file(rad_path),
            }
        )

        if qa_out is not None:
            # Visual verification tile: camera + rotated radar with GT heading arrow and 80.7 deg FOV wedge
            rad_vis = cv2.cvtColor(rad_img, cv2.COLOR_GRAY2BGR)
            cx_p = cy_p = 255
            for rm in (25, 50):
                cv2.circle(rad_vis, (cx_p, cy_p), int(round(rm / MAX_RANGE_M * 255.5)), (0, 95, 0), 1, cv2.LINE_AA)
            h_rad = math.radians(hdg_deg)
            half_rad = math.radians(hfov_deg / 2.0)
            for sgn in (-1.0, 1.0):
                a = h_rad + sgn * half_rad
                cv2.line(rad_vis, (cx_p, cy_p), (int(round(cx_p + 255 * math.sin(a))), int(round(cy_p - 255 * math.cos(a)))), (255, 220, 0), 1, cv2.LINE_AA)
            cv2.arrowedLine(rad_vis, (cx_p, cy_p), (int(round(cx_p + 70 * math.sin(h_rad))), int(round(cy_p - 70 * math.cos(h_rad)))), (0, 255, 255), 2, cv2.LINE_AA, tipLength=0.22)
            cam_sm = cv2.resize(cam_img, (512, 371), interpolation=cv2.INTER_AREA)
            cam_pad = np.zeros((512, 512, 3), dtype=np.uint8)
            cam_pad[70 : 70 + 371] = cam_sm
            pair = np.hstack([cam_pad, rad_vis])
            cv2.putText(pair, f"{cam_id} -> {rad_id}  hdg={hdg_deg:.1f}deg  (#{r_idx})", (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.72, (0, 255, 255), 2, cv2.LINE_AA)
            qa_tiles.append((cam_id, pair))

    # Sort alignments by cam_01..cam_12
    alignments = {k: alignments[k] for k in sorted(alignments)}
    manifest_items.sort(key=lambda x: x["cam_id"])

    # Write tests/gt.json
    gt_payload = {
        "task_id": TASK_ID,
        "schema_version": "1.4",
        "source_sequence": SEQ_NAME,
        "camera_hfov_deg": round(hfov_deg, 4),
        "radar_max_range_m": MAX_RANGE_M,
        "radar_size_px": RADAR_SIZE,
        "min_scene_separation_m": round(min_sep_m, 2),
        "tolerance": {"heading_deg": HEADING_TOL_DEG},
        "alignments": alignments,
    }
    gt_path = task_dir / "tests" / "gt.json"
    gt_path.write_text(json.dumps(gt_payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    # Write solution/solve.sh (LF endings, exact GT JSON)
    oracle_json = json.dumps({"alignments": alignments}, indent=2, sort_keys=True)
    solve_sh = (
        "#!/usr/bin/env bash\n"
        "set -euo pipefail\n"
        'WORKSPACE_DIR="${VLE_WORKSPACE_DIR:-/workspace}"\n'
        'mkdir -p "${WORKSPACE_DIR}"\n'
        "cat <<'EOF' > \"${WORKSPACE_DIR}/answer.json\"\n"
        f"{oracle_json}\n"
        "EOF\n"
    )
    solve_path = task_dir / "solution" / "solve.sh"
    solve_path.write_text(solve_sh, encoding="utf-8", newline="\n")
    solve_path.chmod(0o755)

    # Write authoring/pool_manifest.json
    total_asset_bytes = sum(p.stat().st_size for p in list(cam_dir.glob("*.png")) + list(rad_dir.glob("*.png")))
    manifest = {
        "task_id": TASK_ID,
        "seed": SEED,
        "source_dataset": "University of Toronto ASRL Boreas Dataset (CC-BY-4.0)",
        "source_sequence": SEQ_NAME,
        "camera_resolution_px": [CAM_OUT_W, CAM_OUT_H],
        "camera_hfov_deg": round(hfov_deg, 4),
        "camera_azimuth_in_radar_deg": round(math.degrees(cam_az_in_radar), 4),
        "radar_resolution_px": [RADAR_SIZE, RADAR_SIZE],
        "radar_max_range_m": MAX_RANGE_M,
        "min_pairwise_scene_separation_m": round(min_sep_m, 2),
        "total_asset_bytes": total_asset_bytes,
        "total_asset_mib": round(total_asset_bytes / (1024 * 1024), 3),
        "items": manifest_items,
    }
    (task_dir / "authoring" / "pool_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    if qa_out is not None:
        qa_tiles.sort(key=lambda x: x[0])
        ordered = [t for _, t in qa_tiles]
        for p_idx in range(2):
            sub = ordered[p_idx * 6 : (p_idx + 1) * 6]
            grid = np.vstack([np.hstack(sub[r * 2 : (r + 1) * 2]) for r in range(3)])
            out_file = qa_out.parent / f"{qa_out.stem}_p{p_idx + 1}{qa_out.suffix}"
            cv2.imwrite(str(out_file), grid, [cv2.IMWRITE_JPEG_QUALITY, 92])
            print(f"Wrote QA sheet: {out_file} {grid.shape}")

    print(
        f"Built {TASK_ID}: {n} pairs, min_sep={min_sep_m:.1f} m, "
        f"total_assets={total_asset_bytes / (1024 * 1024):.2f} MiB, hfov={hfov_deg:.2f} deg"
    )


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, type=Path, help="Path to downloaded boreas-2021-03-30-14-23 directory")
    ap.add_argument("--task-dir", default=Path(__file__).resolve().parent.parent, type=Path)
    ap.add_argument("--qa-out", default=None, type=Path, help="Optional scratch path for visual QA montages")
    args = ap.parse_args()
    build(args.src, args.task_dir, args.qa_out)


if __name__ == "__main__":
    main()
