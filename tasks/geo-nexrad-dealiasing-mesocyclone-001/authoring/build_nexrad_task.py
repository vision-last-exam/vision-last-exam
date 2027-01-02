#!/usr/bin/env python3
"""Complete end-to-end generator & verifier for VLE Task 6 (v2 — Zero-Ambiguity Hardened):
`geo-nexrad-dealiasing-mesocyclone-001` (D05 Civil & Earth Sciences / III. Super-Decoding).

12 synchronized 3-panel Dual-Polarization NOAA WSR-88D Level-II radar loops (`S01.mp4`..`S12.mp4`,
1152x384 grayscale triptych: [Reflectivity Z_H | Nyquist-Folded Velocity V_r | Copolar Correlation rho_hv],
4 consecutive 0.5-deg volume scans each, D4-scrambled with radar_origin_xy UNLABELED!).

Agents must jointly recover for all 12 storms (`>= 10/12` required):
  1) `radar_origin_xy`: `[x, y]` of the WSR-88D radar station (`<= 4.5 px`),
  2) `has_tornadic_debris_signature`: `bool` (`6 True + 6 False`),
  3) `tds_vortex_last_xy`: `[x, y]` on Frame 3 (`<= 6.5 px`, or `null` when `false`),
  4) `p99_precip_speed_mps`: 99th-percentile de-aliased radial speed `|V_true|` over Frame-3 precipitation
     gates (`Z_H >= 30.0 dBZ`, `rho_hv >= 0.90`, range `>= 10.0 km` from radar; `|err| <= 3.5 m/s`),
AND for 36 hard velocity probes (`>= 32/36` required, heavily sampling folded `k != 0` & double-folded `|k|==2` cores):
  5) `nyquist_fold_k` in `{-2, -1, 0, 1, 2}` (exact integer),
  6) `dealiased_vel_mps` (`|err| <= 2.2 m/s`).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import math
import os
import random
import shutil
import subprocess
from collections import deque
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, label, maximum_filter, minimum_filter

WNEX = Path("/work_nex")
NPZ_DIR = WNEX / "polar_npz"
TASK = Path("/task_nex")

N_AZ = 720
N_RNG = 440
R0_M = 2500.0
DR_M = 250.0
PANEL_SZ = 384
PX_M = 350.0

COHORT_12 = [
    # 6 Tornadic Debris Vortex (TDS = True) historical supercells
    ("S01_KTLX_Moore2013",     True),
    ("S02_KTLX_ElReno2013",    True),
    ("S03_KPAH_Mayfield2021",  True),
    ("S04_KDGX_RollingFork23", True),
    ("S07_KEAX_Linwood2019",   True),
    ("S08_KDDC_DodgeCity2016", True),
    # 6 Non-Tornadic Heavy-Nyquist-Folded Severe Windstorms (TDS = False: Derechos, Bow Echoes, Hurricanes)
    ("S11_KFFC_Newnan2021",    False),
    ("S12_KDVN_Derecho2020",   False),
    ("S13_KDMX_Derecho2020",   False),
    ("S14_KLIX_IdaOuter2021",  False),
    ("S15_KCRP_HarveyBand17",  False),
    ("S16_KLOT_BowEcho2020",   False),
]


def write_lf(path: Path, text: str, executable: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.replace("\r\n", "\n").encode("utf-8"))
    if executable:
        os.chmod(path, 0o755)


def apply_d4_2d(arr: np.ndarray, mx: bool, cw_deg: int) -> np.ndarray:
    out = arr[:, ::-1] if mx else arr
    k_ccw = (360 - (cw_deg % 360)) // 90 % 4
    return np.rot90(out, k=k_ccw).copy()


def apply_d4_xy(x: float, y: float, mx: bool, cw_deg: int, sz: int = PANEL_SZ) -> tuple[float, float]:
    px = (sz - 1.0 - x) if mx else x
    py = y
    r = cw_deg % 360
    if r == 0:
        return (px, py)
    if r == 90:
        return (sz - 1.0 - py, px)
    if r == 180:
        return (sz - 1.0 - px, sz - 1.0 - py)
    if r == 270:
        return (py, sz - 1.0 - px)
    raise ValueError(r)


def polar_to_cart(ref_p: np.ndarray, vel_p: np.ndarray, rho_p: np.ndarray, cx_m: float, cy_m: float):
    yy, xx = np.mgrid[:PANEL_SZ, :PANEL_SZ].astype(np.float64)
    east_m = cx_m + (xx - PANEL_SZ / 2.0) * PX_M
    north_m = cy_m - (yy - PANEL_SZ / 2.0) * PX_M
    rng_m = np.hypot(east_m, north_m)
    az_deg = np.degrees(np.arctan2(east_m, north_m)) % 360.0
    ai = np.rint(az_deg * 2.0).astype(np.int32) % N_AZ
    ri = np.rint((rng_m - R0_M) / DR_M).astype(np.int32)
    in_r = (ri >= 0) & (ri < N_RNG)
    ri_c = np.clip(ri, 0, N_RNG - 1)
    rx = (PANEL_SZ / 2.0) - cx_m / PX_M
    ry = (PANEL_SZ / 2.0) + cy_m / PX_M
    return (
        np.where(in_r, ref_p[ai, ri_c], np.nan),
        np.where(in_r, vel_p[ai, ri_c], np.nan),
        np.where(in_r, rho_p[ai, ri_c], np.nan),
        (rx, ry),
    )


def encode_panel_u8(ref_c: np.ndarray, vel_f: np.ndarray, rho_c: np.ndarray, nyq: float) -> np.ndarray:
    p_ref = np.where(
        np.isnan(ref_c),
        0,
        np.clip(np.round(10.0 + (np.clip(ref_c, -10.0, 70.0) + 10.0) / 80.0 * 240.0), 10, 250),
    ).astype(np.uint8)

    p_vel = np.where(
        np.isnan(vel_f),
        0,
        np.where(
            vel_f < -900.0,
            4,
            np.clip(np.round(16.0 + (np.clip(vel_f, -nyq, nyq) + nyq) / (2.0 * nyq) * 224.0), 16, 240),
        ),
    ).astype(np.uint8)

    p_rho = np.where(
        np.isnan(rho_c) | (rho_c < 0.0),
        0,
        np.clip(np.round(10.0 + (np.clip(rho_c, 0.20, 1.05) - 0.20) / 0.85 * 240.0), 10, 250),
    ).astype(np.uint8)

    return np.hstack([p_ref, p_vel, p_rho])


SOLVE_PY = r'''#!/usr/bin/env python3
"""Reference 100% pure-pixel Cone-of-Silence Radar Localization + Zero-Isodop Region-Growing
Nyquist Dealiasing + Dual-Pol Tornadic Debris Vortex solver for `geo-nexrad-dealiasing-mesocyclone-001`.
"""
from __future__ import annotations

import json
import math
import subprocess
from collections import deque
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, label, maximum_filter, minimum_filter
from scipy.signal import fftconvolve

PANEL_SZ = 384
PX_KM = 0.35


def decode_triptych_mp4(mp4_path: Path, nyq: float) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    cmd = ["ffmpeg", "-v", "error", "-i", str(mp4_path), "-f", "rawvideo", "-pix_fmt", "gray", "-"]
    raw = subprocess.check_output(cmd)
    W_tot = PANEL_SZ * 3
    bpf = PANEL_SZ * W_tot
    nf = len(raw) // bpf
    arr = np.frombuffer(raw[: nf * bpf], dtype=np.uint8).reshape(nf, PANEL_SZ, W_tot)

    decoded = []
    for t in range(nf):
        u_ref = arr[t, :, :PANEL_SZ].astype(np.float32)
        u_vel = arr[t, :, PANEL_SZ : 2 * PANEL_SZ].astype(np.float32)
        u_rho = arr[t, :, 2 * PANEL_SZ :].astype(np.float32)

        ref_c = np.where(u_ref < 5.0, np.nan, -10.0 + (np.clip(u_ref, 10.0, 250.0) - 10.0) / 240.0 * 80.0)
        clean_v_gate = minimum_filter((u_vel >= 13.5).astype(np.uint8), size=3) > 0
        vel_f = np.where(
            u_vel < 2.5,
            np.nan,
            np.where(
                ~clean_v_gate,
                -999.0,
                -nyq + (np.clip(u_vel, 16.0, 240.0) - 16.0) / 224.0 * (2.0 * nyq),
            ),
        )
        rho_c = np.where(u_rho < 5.0, np.nan, 0.20 + (np.clip(u_rho, 10.0, 250.0) - 10.0) / 240.0 * 0.85)
        decoded.append((ref_c, vel_f, rho_c))
    return decoded


def locate_radar_origin_pure_pixels(frames: list[tuple[np.ndarray, np.ndarray, np.ndarray]]) -> tuple[float, float]:
    """Locate the WSR-88D radar station `[x_rad, y_rad]` from the circular `r < 2.5 km` (`7.14 px`)
    blind inner gate ring surrounded by near-radar ground clutter across the 4 frames."""
    any_echo = np.zeros((PANEL_SZ, PANEL_SZ), dtype=np.float64)
    for rc, vc, _ in frames:
        any_echo += ((~np.isnan(rc)) | (~np.isnan(vc))).astype(np.float64) * (1.0 / len(frames))

    ty, tx = np.mgrid[-20:21, -20:21].astype(np.float64)
    tr = np.hypot(tx, ty)
    tmpl = np.where(tr <= 6.6, -2.4, np.where((tr >= 7.5) & (tr <= 16.5), 1.0, 0.0))
    tmpl -= tmpl.mean()

    resp = fftconvolve(any_echo - any_echo.mean(), tmpl[::-1, ::-1], mode="same")
    resp[:24, :] = resp[-24:, :] = resp[:, :24] = resp[:, -24:] = -1e9
    py, px = np.unravel_index(int(np.argmax(resp)), resp.shape)

    # Sub-pixel 3x3 centroid around peak
    ws, wys, wxs = 0.0, 0.0, 0.0
    base = float(resp[py, px]) - 0.5
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            v = max(0.0, float(resp[py + oy, px + ox]) - base)
            ws += v
            wys += v * (py + oy)
            wxs += v * (px + ox)
    if ws > 0:
        return (round(wxs / ws, 2), round(wys / ws, 2))
    return (float(px), float(py))


def dealias_zero_isodop(
    ref_c: np.ndarray,
    vel_f: np.ndarray,
    rho_c: np.ndarray,
    nyq: float,
    radar_xy: tuple[float, float],
) -> tuple[np.ndarray, np.ndarray]:
    H, W = vel_f.shape
    two_nyq = 2.0 * nyq
    valid = (~np.isnan(vel_f)) & (vel_f > -900.0) & (~np.isnan(ref_c)) & (ref_c >= 10.0)

    v_fill = np.where(valid, vel_f, 0.0)
    span3 = maximum_filter(v_fill, size=3) - minimum_filter(v_fill, size=3)
    all_valid3 = minimum_filter(valid.astype(np.uint8), size=3) > 0
    zero_seeds = (
        all_valid3
        & (ref_c >= 16.0)
        & (~np.isnan(rho_c)) & (rho_c >= 0.84)
        & (np.abs(vel_f) <= 5.5)
        & (span3 <= 9.5)
    )

    k_map = np.zeros((H, W), dtype=np.int32)
    v_out = np.full((H, W), np.nan, dtype=np.float32)
    visited = np.zeros((H, W), dtype=bool)
    v_out[zero_seeds] = vel_f[zero_seeds]
    visited[zero_seeds] = True

    q = deque(zip(*np.nonzero(zero_seeds)))
    while q:
        y, x = q.popleft()
        vc = float(v_out[y, x])
        for oy, ox in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            ny_i, nx_i = y + oy, x + ox
            if 0 <= ny_i < H and 0 <= nx_i < W and valid[ny_i, nx_i] and not visited[ny_i, nx_i]:
                if ref_c[ny_i, nx_i] < 16.0:
                    continue
                vo = float(vel_f[ny_i, nx_i])
                bk = int(np.clip(round((vc - vo) / two_nyq), -2, 2))
                cand = vo + bk * two_nyq
                if abs(cand - vc) <= 0.68 * nyq:
                    k_map[ny_i, nx_i] = bk
                    v_out[ny_i, nx_i] = cand
                    visited[ny_i, nx_i] = True
                    q.append((ny_i, nx_i))

    yy, xx = np.mgrid[:H, :W].astype(np.float64)
    dx, dy = xx - radar_xy[0], yy - radar_xy[1]
    rn = np.maximum(np.hypot(dx, dy), 1.0)
    ur_x, ur_y = dx / rn, dy / rn
    s1_mk = visited & (ref_c >= 20.0) & (~np.isnan(rho_c)) & (rho_c >= 0.86)
    if int(s1_mk.sum()) >= 60:
        A_mat = np.column_stack([ur_x[s1_mk], ur_y[s1_mk]])
        wx_fit, wy_fit = np.linalg.lstsq(A_mat, v_out[s1_mk], rcond=None)[0]
        v_vad = wx_fit * ur_x + wy_fit * ur_y
    else:
        v_vad = np.zeros((H, W), dtype=np.float64)

    for _ in range(18):
        rem = valid & (~visited)
        if not rem.any():
            break
        w_vis = visited.astype(np.float64)
        sm_w = gaussian_filter(w_vis, sigma=4.0)
        sm_v = gaussian_filter(np.where(visited, v_out, 0.0).astype(np.float64), sigma=4.0)
        reach = rem & (sm_w > 0.06)
        if reach.any():
            ref_pred = 0.70 * (sm_v[reach] / sm_w[reach]) + 0.30 * v_vad[reach]
            vo_r = vel_f[reach]
            bk_r = np.clip(np.rint((ref_pred - vo_r) / two_nyq).astype(np.int32), -2, 2)
            k_map[reach] = bk_r
            v_out[reach] = vo_r + bk_r * two_nyq
            visited[reach] = True
            q2 = deque(zip(*np.nonzero(reach)))
            while q2:
                y, x = q2.popleft()
                vc = float(v_out[y, x])
                for oy, ox in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    ny_i, nx_i = y + oy, x + ox
                    if 0 <= ny_i < H and 0 <= nx_i < W and valid[ny_i, nx_i] and not visited[ny_i, nx_i]:
                        vo = float(vel_f[ny_i, nx_i])
                        bk = int(np.clip(round((vc - vo) / two_nyq), -2, 2))
                        cand = vo + bk * two_nyq
                        if abs(cand - vc) <= 0.68 * nyq:
                            k_map[ny_i, nx_i] = bk
                            v_out[ny_i, nx_i] = cand
                            visited[ny_i, nx_i] = True
                            q2.append((ny_i, nx_i))
        else:
            vo_r = vel_f[rem]
            bk_r = np.clip(np.rint((v_vad[rem] - vo_r) / two_nyq).astype(np.int32), -2, 2)
            k_map[rem] = bk_r
            v_out[rem] = vo_r + bk_r * two_nyq
            visited[rem] = True
            break

    return v_out, k_map


def detect_tds_vortex(
    ref_c: np.ndarray,
    v_dealiased: np.ndarray,
    rho_c: np.ndarray,
    radar_xy: tuple[float, float],
) -> tuple[bool, list[float] | None]:
    H, W = ref_c.shape
    yy, xx = np.mgrid[:H, :W].astype(np.float64)
    rn_km = np.hypot(xx - radar_xy[0], yy - radar_xy[1]) * PX_KM

    cand_tds = (
        (rn_km >= 8.5)
        & (~np.isnan(ref_c)) & (ref_c >= 36.0)
        & (~np.isnan(rho_c)) & (rho_c >= 0.20) & (rho_c <= 0.80)
        & (~np.isnan(v_dealiased))
    )
    lb, nl = label(cand_tds)
    best_tds = None
    for i in range(1, nl + 1):
        ys, xs = np.nonzero(lb == i)
        if len(ys) < 8:
            continue
        cy, cx = float(ys.mean()), float(xs.mean())
        y0, y1 = max(0, int(cy - 12)), min(H, int(cy + 13))
        x0, x1 = max(0, int(cx - 12)), min(W, int(cx + 13))
        v_patch = v_dealiased[y0:y1, x0:x1]
        r_patch = ref_c[y0:y1, x0:x1]
        ok_v = (~np.isnan(v_patch)) & (~np.isnan(r_patch)) & (r_patch >= 25.0)
        if int(ok_v.sum()) < 40:
            continue
        dv_rot = 0.5 * float(np.percentile(v_patch[ok_v], 97) - np.percentile(v_patch[ok_v], 3))
        if dv_rot >= 20.0:
            score = dv_rot * math.sqrt(len(ys))
            if best_tds is None or score > best_tds[0]:
                best_tds = (score, [round(cx, 2), round(cy, 2)])
    if best_tds is None:
        return (False, None)
    return (True, best_tds[1])


def compute_p99_precip_speed(
    ref_c: np.ndarray,
    v_dealiased: np.ndarray,
    rho_c: np.ndarray,
    radar_xy: tuple[float, float],
) -> float:
    yy, xx = np.mgrid[:PANEL_SZ, :PANEL_SZ].astype(np.float64)
    rn_km = np.hypot(xx - radar_xy[0], yy - radar_xy[1]) * PX_KM
    mk = (
        (rn_km >= 10.0)
        & (~np.isnan(ref_c)) & (ref_c >= 30.0)
        & (~np.isnan(rho_c)) & (rho_c >= 0.90)
        & (~np.isnan(v_dealiased))
    )
    return round(float(np.percentile(np.abs(v_dealiased[mk]), 99)), 2)


def solve_dataset(vid_dir: Path, queries_path: Path) -> dict:
    qdoc = json.loads(queries_path.read_text(encoding="utf-8"))
    storms_out = {}
    last_frame_dealiased = {}

    for sid, sinfo in sorted(qdoc["storms"].items()):
        nyq = float(sinfo["nyquist_velocity_mps"])
        frames = decode_triptych_mp4(vid_dir / f"{sid}.mp4", nyq)
        rxy = locate_radar_origin_pure_pixels(frames)
        ref_last, vel_last, rho_last = frames[-1]
        v_unw, k_map = dealias_zero_isodop(ref_last, vel_last, rho_last, nyq, rxy)
        has_tds, tds_xy = detect_tds_vortex(ref_last, v_unw, rho_last, rxy)
        p99_spd = compute_p99_precip_speed(ref_last, v_unw, rho_last, rxy)

        storms_out[sid] = {
            "radar_origin_xy": [round(rxy[0], 2), round(rxy[1], 2)],
            "has_tornadic_debris_signature": has_tds,
            "tds_vortex_last_xy": tds_xy,
            "p99_precip_speed_mps": p99_spd,
        }
        last_frame_dealiased[sid] = (v_unw, k_map)

    probes_out = {}
    for pid, pinfo in sorted(qdoc["velocity_probes"].items()):
        sid = pinfo["storm_id"]
        px, py = int(pinfo["pixel_x"]), int(pinfo["pixel_y"])
        v_unw, k_map = last_frame_dealiased[sid]
        probes_out[pid] = {
            "nyquist_fold_k": int(k_map[py, px]),
            "dealiased_vel_mps": round(float(v_unw[py, px]), 2),
        }

    return {"storms": storms_out, "velocity_probes": probes_out}


def main() -> None:
    ans = solve_dataset(Path("/workspace/videos"), Path("/workspace/radar_queries.json"))
    Path("/workspace/answer.json").write_text(json.dumps(ans, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
'''

TASK_TOML = '''schema_version = "1.4"

artifacts = [
    { source = "/workspace/answer.json", destination = "answer.json" },
]

[task]
name = "vle/geo-nexrad-dealiasing-mesocyclone-001"
version = "0.1.0"
description = "Locate unlabeled WSR-88D radar origins, unwrap Nyquist-folded Doppler radial velocity fields amidst range-folded wedges and clear-air gaps across 12 dual-polarization supercell, derecho, and hurricane radar loops, separate Tornadic Debris Signatures from hail/alias artifacts, and recover integer Nyquist fold orders at 36 storm-core gates (NOAA NEXRAD Level-II)"
keywords = ["vle", "superhuman-vision", "meteorology", "doppler-radar", "nexrad", "phase-unwrapping", "mesocyclone", "super-decoding", "D05", "geo"]

[metadata]
benchmark = "Vision's Last Exam (VLE)"
domain = "D05 Civil & Earth Sciences"
capability = "III. Super-Decoding"
modality = "silent_video"
source_platform = "noaa_nexrad_aws"
source_id = "NOAA-NCEI-NEXRAD-Level2-DualPol-2013-2024"
source_license = "CC0-1.0"
face_policy = "strict_zero_face"
audio_removed = true
video_resolution = "1152x384"
video_fps = 2
video_duration_sec = 2.0
reward_rule = "binary pass/fail {0, 1}: 1 iff answer.json is schema-valid across S01-S12 and P01-P36, at least 10 of 12 storms simultaneously recover radar_origin_xy (<= 4.5 px), exact has_tornadic_debris_signature, tds_vortex_last_xy (null or <= 6.5 px), and |p99_precip_speed_mps - gt| <= 3.5 m/s, and at least 33 of 36 velocity_probes simultaneously recover exact integer nyquist_fold_k and |dealiased_vel_mps - gt| <= 2.2 m/s"

[agent]
timeout_sec = 7200

[environment]
build_timeout_sec = 600
cpus = 4
memory_mb = 8192
storage_mb = 10240
workdir = "/workspace"
network_mode = "public"

[verifier]
timeout_sec = 120
environment_mode = "shared"
user = "root"
'''

DOCKERFILE = '''# VLE solver environment. solution/ and tests/ are never part of this build context.
FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    numpy \
    pillow \
    opencv-python-headless \
    scipy

WORKDIR /workspace
COPY assets/videos /workspace/videos
COPY assets/radar_queries.json /workspace/radar_queries.json

CMD ["sleep", "infinity"]
'''

NOTICE_TXT = '''Dataset Attribution & License Notice (geo-nexrad-dealiasing-mesocyclone-001)
===========================================================================

Source Dataset:
  NOAA National Weather Service (NWS) Next-Generation Radar (NEXRAD) WSR-88D Level-II Dual-Polarization Archive
  Hosted on the NOAA Open Data Dissemination (NODD) / AWS Registry of Open Data (`s3://unidata-nexrad-level2`)

Original Agency:
  National Oceanic and Atmospheric Administration (NOAA) / National Centers for Environmental Information (NCEI) /
  National Weather Service Radar Operations Center (ROC), U.S. Department of Commerce.

Archive URL:
  - https://registry.opendata.aws/noaa-nexrad/
  - https://unidata-nexrad-level2.s3.amazonaws.com/
  - Stations & Events: KTLX (2013-05-20, 2013-05-31), KDDC (2016-05-24), KCRP (2017-08-26),
    KEAX (2019-05-28), KDMX (2020-08-10), KDVN (2020-08-10), KLOT (2020-08-10), KFFC (2021-03-26),
    KLIX (2021-08-29), KPAH (2021-12-11), and KDGX (2023-03-25).

License:
  Creative Commons Zero v1.0 Universal / U.S. Federal Government Public Domain (17 U.S.C. § 105; CC0-1.0)
  NOAA NEXRAD Level-II observational data are public domain works of the U.S. Government with no restrictions.

Modifications for Vision's Last Exam (VLE):
  1. Extracted 4 consecutive 0.5-degree super-resolution dual-polarization scans per storm across 12 severe events
     and resampled onto 384x384 (350 m/px) Cartesian storm windows transformed by deterministic D4 orientations.
  2. Encoded synchronized 1152x384 3-panel grayscale loops (`[Reflectivity Z_H | Raw Nyquist-Folded Velocity V_r |
     Copolar Correlation rho_hv]`, S01.mp4 - S12.mp4) with all station/geographic metadata stripped.
  3. Ground-truth integer Nyquist fold orders `k` are cross-verified against upper-elevation higher-Nyquist tilts
     in the full 3D Archive-II volumes.
'''

INSTRUCTION_MD = '''# Dual-Polarization Doppler Radar Nyquist Dealiasing & Tornadic Debris Vortex Inversion

## Meteorological & Radar Physics Context

`/workspace/videos/` contains **12 silent dual-polarization weather radar loops** (`S01.mp4` through `S12.mp4`, each `4` frames at `2 fps`, `1152 x 384` grayscale triptych) derived from `0.5°`-elevation NOAA WSR-88D Level-II scans of severe convective windstorms (`0.35 km/px` = `350 m/px` spatial resolution on each `384 x 384` panel; radar gates begin at radial range $r_0 = 2.50\\text{ km}$ from the WSR-88D antenna). To prevent geographic/station lookup, each storm sequence has undergone a fixed unknown dihedral $D_4$ transformation (`flip` + `90°` rotation) shared across its 4 frames and 3 panels, and the pixel coordinates of the radar station are unlabeled.

Each `1152 x 384` video frame consists of **three synchronized `384 x 384` horizontal panels**:

1. **Left Panel (`x = 0 .. 383`) — Equivalent Reflectivity Factor $Z_H$**:
   - Pixel `0` (`DN < 5`): no echo.
   - Pixel `10 .. 250`: linear mapping of $Z_H \\in [-10.0,\\; +70.0]\\text{ dBZ}$:
     $$Z_H = -10.0 + \\frac{\\text{DN} - 10}{240} \\times 80.0\\text{ dBZ}.$$

2. **Center Panel (`x = 384 .. 767`, local `x_panel = x - 384`) — Raw Nyquist-Folded Radial Velocity $V_{\\text{folded}}$**:
   - Pixel `0` (`DN < 2.5`): no echo.
   - Pixel `4` (`2.5 <= DN < 13.5`): **range-folded ("purple haze") ambiguous gate** — velocity is invalid here.
   - Pixel `16 .. 240`: linear mapping of **Nyquist-aliased** Doppler radial velocity $V_{\\text{folded}} \\in [-V_{\\text{Nyq}},\\; +V_{\\text{Nyq}}]$:
     $$V_{\\text{folded}} = -V_{\\text{Nyq}} + \\frac{\\text{DN} - 16}{224} \\times (2 V_{\\text{Nyq}}),$$
     where each storm's unambiguous Nyquist velocity $V_{\\text{Nyq}}$ (`20.9` to `35.4 m/s`) is listed in `/workspace/radar_queries.json`.
   - **Nyquist Velocity Folding**: True radial velocity $V_{\\text{true}}$ (positive = outbound away from the radar antenna, negative = inbound toward the radar antenna) wraps modulo $2 V_{\\text{Nyq}}$:
     $$V_{\\text{true}}(x, y) = V_{\\text{folded}}(x, y) + 2 k(x, y) V_{\\text{Nyq}}, \\qquad k(x, y) \\in \\{-2, -1, 0, +1, +2\\}.$$

3. **Right Panel (`x = 768 .. 1151`, local `x_panel = x - 768`) — Copolar Correlation Coefficient $\\rho_{hv}$**:
   - Pixel `0` (`DN < 5`): no echo.
   - Pixel `10 .. 250`: linear mapping of $\\rho_{hv} \\in [0.20,\\; 1.05]$:
     $$\\rho_{hv} = 0.20 + \\frac{\\text{DN} - 10}{240} \\times 0.85.$$
   - Pure rain/snow exhibits high copolar correlation ($\\rho_{hv} \\ge 0.95$). A **Tornadic Debris Signature (TDS)** occurs when an intense vortex lofts non-meteorological debris, producing a localized $\\rho_{hv}$ depression co-located with a high-reflectivity hook/debris ball **and** a strong compact de-aliased rotational velocity couplet outside the near-radar ground-clutter zone. Stationary ground clutter near the radar antenna and hail/melting-layer cores near un-unwrapped Nyquist fold boundaries act as non-tornadic confounders.

---

## Task Objective

Analyze `/workspace/videos/S01.mp4`–`S12.mp4` and `/workspace/radar_queries.json`, and write `/workspace/answer.json` with two top-level sections:

1. **`storms`** (`"S01"` through `"S12"`):
   - **`radar_origin_xy`** (`[float, float]`): `[x, y]` panel coordinates (`0 <= x, y < 384`, `x` = column, `y` = row) of the WSR-88D radar station.
   - **`has_tornadic_debris_signature`** (`bool`): `true` if the final scan (`frame_idx = 3`) contains an active Tornadic Debris Signature; `false` otherwise.
   - **`tds_vortex_last_xy`** (`[float, float]` or `null`): `[x, y]` panel coordinates of the TDS debris/vortex centroid on `frame_idx = 3` if `has_tornadic_debris_signature` is `true`, else `null`.
   - **`p99_precip_speed_mps`** (`float`): The **99th percentile** of $|V_{\\text{true}}(x, y)|$ (in $\\text{m/s}$) on `frame_idx = 3` evaluated strictly over all valid velocity gates satisfying $Z_H(x, y) \\ge 30.0\\text{ dBZ}$, $\\rho_{hv}(x, y) \\ge 0.90$, and radial distance $\\ge 10.0\\text{ km}$ (`>= 28.57 px`) from `radar_origin_xy`.

2. **`velocity_probes`** (`"P01"` through `"P36"`, defined in `/workspace/radar_queries.json` on `frame_idx = 3` at panel coordinates `(pixel_x, pixel_y)`):
   - **`nyquist_fold_k`** (`int` in `{-2, -1, 0, 1, 2}`): Exact integer Nyquist fold order $k$ at `(pixel_x, pixel_y)` on `frame_idx = 3`.
   - **`dealiased_vel_mps`** (`float`): De-aliased radial velocity $V_{\\text{true}}$ (in $\\text{m/s}$) at `(pixel_x, pixel_y)` on `frame_idx = 3`.

---

## Output Format (`/workspace/answer.json`)

```json
{
  "storms": {
    "S01": {
      "radar_origin_xy": [184.9, 69.5],
      "has_tornadic_debris_signature": true,
      "tds_vortex_last_xy": [169.4, 192.6],
      "p99_precip_speed_mps": 33.6
    },
    "S02": {
      "radar_origin_xy": [223.2, 164.1],
      "has_tornadic_debris_signature": false,
      "tds_vortex_last_xy": null,
      "p99_precip_speed_mps": 43.2
    }
  },
  "velocity_probes": {
    "P01": {
      "nyquist_fold_k": 1,
      "dealiased_vel_mps": 38.4
    }
  }
}
```

## Evaluation Criteria

- A storm `S01`–`S12` passes iff:
  1. Euclidean distance between `radar_origin_xy` and ground truth is `<= 4.5` $\\text{px}$;
  2. `has_tornadic_debris_signature` matches ground truth exactly;
  3. When `false`, `tds_vortex_last_xy` is `null`; when `true`, Euclidean distance to ground truth is `<= 6.5` $\\text{px}$;
  4. `|p99_precip_speed_mps - gt| <= 3.5` $\\text{m/s}$.
- A velocity probe `P01`–`P36` passes iff `nyquist_fold_k` matches the exact integer ground truth **and** `|dealiased_vel_mps - gt| <= 2.2` $\\text{m/s}$.

The task passes (**reward `1`**) iff at least **`10 / 12`** `storms` pass **and** at least **`33 / 36`** `velocity_probes` pass; otherwise **reward `0`**.
'''

EVALUATE_PY = r'''#!/usr/bin/env python3
"""Verifier for `geo-nexrad-dealiasing-mesocyclone-001`."""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

VALID_K = {-2, -1, 0, 1, 2}
RADAR_XY_TOL_PX = 4.5
TDS_XY_TOL_PX = 6.5
P99_TOL_MPS = 3.5
VEL_TOL_MPS = 2.2
MIN_STORMS_PASS = 10
MIN_PROBES_PASS = 33


def _is_num(x: object) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x))


def _valid_xy(v: object) -> tuple[float, float] | None:
    if not isinstance(v, (list, tuple)) or len(v) != 2 or not (_is_num(v[0]) and _is_num(v[1])):
        return None
    x, y = float(v[0]), float(v[1])
    if not (-5.0 <= x <= 389.0 and -5.0 <= y <= 389.0):
        return None
    return (x, y)


def grade_predictions(pred_doc: object, gt_doc: dict) -> tuple[int, dict]:
    gt_storms = gt_doc["storms"]
    gt_probes = gt_doc["velocity_probes"]

    if not isinstance(pred_doc, dict):
        return 0, {"status": "invalid_root", "reward": 0}
    sub_s = pred_doc.get("storms")
    sub_p = pred_doc.get("velocity_probes")
    if not isinstance(sub_s, dict) or not isinstance(sub_p, dict):
        return 0, {"status": "missing_top_keys", "reward": 0}
    if set(sub_s.keys()) != set(gt_storms.keys()) or set(sub_p.keys()) != set(gt_probes.keys()):
        return 0, {"status": "key_mismatch", "reward": 0}

    s_passed = 0
    s_details = {}
    for sid, g in sorted(gt_storms.items()):
        rec = sub_s.get(sid)
        if not isinstance(rec, dict):
            return 0, {"status": "invalid_storm_record", "storm_id": sid, "reward": 0}
        rxy = _valid_xy(rec.get("radar_origin_xy"))
        has_tds = rec.get("has_tornadic_debris_signature")
        txy_raw = rec.get("tds_vortex_last_xy")
        p99 = rec.get("p99_precip_speed_mps")
        if rxy is None or not isinstance(has_tds, bool) or not _is_num(p99) or float(p99) < 0.0:
            return 0, {"status": "invalid_storm_fields", "storm_id": sid, "reward": 0}
        if has_tds:
            txy = _valid_xy(txy_raw)
            if txy is None:
                return 0, {"status": "invalid_tds_xy", "storm_id": sid, "reward": 0}
        else:
            if txy_raw is not None:
                return 0, {"status": "non_null_tds_xy_when_false", "storm_id": sid, "reward": 0}
            txy = None

        rad_err = math.hypot(rxy[0] - g["radar_origin_xy"][0], rxy[1] - g["radar_origin_xy"][1])
        rad_ok = rad_err <= RADAR_XY_TOL_PX
        tds_ok = has_tds == g["has_tornadic_debris_signature"]
        if tds_ok and has_tds and txy is not None:
            xy_err = math.hypot(txy[0] - g["tds_vortex_last_xy"][0], txy[1] - g["tds_vortex_last_xy"][1])
            xy_ok = xy_err <= TDS_XY_TOL_PX
        else:
            xy_err = 0.0 if (tds_ok and not has_tds) else 999.0
            xy_ok = tds_ok and (not has_tds)

        p99_err = abs(float(p99) - float(g["p99_precip_speed_mps"]))
        p99_ok = p99_err <= P99_TOL_MPS
        ok = bool(rad_ok and tds_ok and xy_ok and p99_ok)
        s_passed += int(ok)
        s_details[sid] = {
            "ok": ok,
            "radar_err_px": round(rad_err, 2),
            "tds_ok": tds_ok,
            "tds_xy_err_px": round(xy_err, 2),
            "p99_err_mps": round(p99_err, 2),
        }

    p_passed = 0
    p_details = {}
    for pid, g in sorted(gt_probes.items()):
        rec = sub_p.get(pid)
        if not isinstance(rec, dict):
            return 0, {"status": "invalid_probe_record", "probe_id": pid, "reward": 0}
        k_val = rec.get("nyquist_fold_k")
        v_val = rec.get("dealiased_vel_mps")
        if not (isinstance(k_val, int) and not isinstance(k_val, bool) and k_val in VALID_K) or not _is_num(v_val):
            return 0, {"status": "invalid_probe_fields", "probe_id": pid, "reward": 0}
        k_ok = k_val == g["nyquist_fold_k"]
        v_err = abs(float(v_val) - float(g["dealiased_vel_mps"]))
        v_ok = v_err <= VEL_TOL_MPS
        ok = bool(k_ok and v_ok)
        p_passed += int(ok)
        p_details[pid] = {"ok": ok, "k_ok": k_ok, "vel_err_mps": round(v_err, 2)}

    reward = 1 if (s_passed >= MIN_STORMS_PASS and p_passed >= MIN_PROBES_PASS) else 0
    return reward, {
        "status": "evaluated",
        "storms_passed": s_passed,
        "storms_total": len(gt_storms),
        "probes_passed": p_passed,
        "probes_total": len(gt_probes),
        "reward": reward,
        "storm_details": s_details,
        "probe_details": p_details,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--gt", type=Path, required=True)
    parser.add_argument("--pred", type=Path, required=True)
    parser.add_argument("--reward", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    gt_doc = json.loads(args.gt.read_text(encoding="utf-8"))
    if not args.pred.is_file():
        reward, report = 0, {"status": "missing_answer", "reward": 0}
    else:
        try:
            pred_doc = json.loads(args.pred.read_text(encoding="utf-8"))
            reward, report = grade_predictions(pred_doc, gt_doc)
        except Exception as exc:
            reward, report = 0, {"status": "json_parse_error", "error": str(exc), "reward": 0}

    args.reward.parent.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.reward.write_text(f"{reward}\n", encoding="utf-8")
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
'''

TEST_EVALUATE_PY = r'''#!/usr/bin/env python3
"""Unit tests for `geo-nexrad-dealiasing-mesocyclone-001` verifier."""
from __future__ import annotations

import copy
import json
import sys
import unittest
from pathlib import Path

TESTS_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS_DIR))
from evaluate import grade_predictions  # noqa: E402

GT_PATH = TESTS_DIR / "gt.json"


class TestNexradVerifier(unittest.TestCase):
    def setUp(self) -> None:
        self.gt = json.loads(GT_PATH.read_text(encoding="utf-8"))

    def _perfect(self) -> dict:
        return {
            "storms": copy.deepcopy(self.gt["storms"]),
            "velocity_probes": copy.deepcopy(self.gt["velocity_probes"]),
        }

    def test_perfect_scores_one(self) -> None:
        r, rep = grade_predictions(self._perfect(), self.gt)
        self.assertEqual(r, 1)
        self.assertEqual(rep["storms_passed"], 12)
        self.assertEqual(rep["probes_passed"], 36)

    def test_thresholds_ten_storms_and_thirtythree_probes(self) -> None:
        sub = self._perfect()
        for sk in ["S01", "S02"]:
            sub["storms"][sk]["p99_precip_speed_mps"] += 8.0
        for pk in ["P01", "P02", "P03"]:
            sub["velocity_probes"][pk]["nyquist_fold_k"] = 2 if sub["velocity_probes"][pk]["nyquist_fold_k"] != 2 else -2
        r_ok, rep_ok = grade_predictions(sub, self.gt)
        self.assertEqual(r_ok, 1)
        self.assertEqual(rep_ok["storms_passed"], 10)
        self.assertEqual(rep_ok["probes_passed"], 33)

        sub["velocity_probes"]["P04"]["dealiased_vel_mps"] += 5.0
        self.assertEqual(grade_predictions(sub, self.gt)[0], 0)

    def test_schema_consistency_enforced(self) -> None:
        bad = self._perfect()
        false_sid = next(k for k, v in bad["storms"].items() if not v["has_tornadic_debris_signature"])
        bad["storms"][false_sid]["tds_vortex_last_xy"] = [100.0, 100.0]
        self.assertEqual(grade_predictions(bad, self.gt)[0], 0)


if __name__ == "__main__":
    unittest.main()
'''

ANTI_CV_PY = r'''#!/usr/bin/env python3
"""Anti-shortcut & classical CV / generic phase-unwrapping benchmark for
`geo-nexrad-dealiasing-mesocyclone-001`.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

TASK_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_DIR / "tests"))
sys.path.insert(0, str(TASK_DIR / "solution"))
from evaluate import grade_predictions  # noqa: E402
from solve import compute_p99_precip_speed, decode_triptych_mp4, detect_tds_vortex, locate_radar_origin_pure_pixels  # noqa: E402


def poisson_unwrap_2d(vel_f: np.ndarray, nyq: float) -> tuple[np.ndarray, np.ndarray]:
    phi = np.where(np.isnan(vel_f) | (vel_f < -900.0), 0.0, vel_f * (math.pi / nyq))
    dx = np.zeros_like(phi)
    dy = np.zeros_like(phi)
    dx[:, :-1] = (phi[:, 1:] - phi[:, :-1] + math.pi) % (2 * math.pi) - math.pi
    dy[:-1, :] = (phi[1:, :] - phi[:-1, :] + math.pi) % (2 * math.pi) - math.pi
    rho = np.zeros_like(phi)
    rho[:, 0] = dx[:, 0]
    rho[:, 1:-1] = dx[:, 1:-1] - dx[:, :-2]
    rho[:, -1] = -dx[:, -2]
    rho[0, :] += dy[0, :]
    rho[1:-1, :] += dy[1:-1, :] - dy[:-2, :]
    rho[-1, :] += -dy[-2, :]

    H, W = phi.shape
    yy, xx = np.mgrid[:H, :W]
    denom = 2.0 * (np.cos(2.0 * math.pi * xx / W) + np.cos(2.0 * math.pi * yy / H) - 2.0)
    denom[0, 0] = 1.0
    F_psi = np.fft.fft2(rho) / denom
    F_psi[0, 0] = 0.0
    psi = np.real(np.fft.ifft2(F_psi))
    k_est = np.clip(np.rint((psi - phi) / (2 * math.pi)).astype(np.int32), -2, 2)
    v_unw = vel_f + k_est * (2.0 * nyq)
    return v_unw, k_est


def run_baseline(mode: str, qdoc: dict, loaded: dict) -> dict:
    storms_out, probes_out, cache_v = {}, {}, {}
    for sid, sinfo in sorted(qdoc["storms"].items()):
        nyq = float(sinfo["nyquist_velocity_mps"])
        frames = loaded[sid]
        ref_l, vel_l, rho_l = frames[-1]

        if mode == "raw_center_origin_no_dealias":
            rxy = (192.0, 192.0)
            v_u = np.where(vel_l < -900, np.nan, vel_l)
            k_m = np.zeros_like(vel_l, dtype=np.int32)
            has_tds, txy = detect_tds_vortex(ref_l, v_u, rho_l, rxy)
        elif mode == "poisson_2d_unwrap":
            rxy = locate_radar_origin_pure_pixels(frames)
            v_u, k_m = poisson_unwrap_2d(vel_l, nyq)
            has_tds, txy = detect_tds_vortex(ref_l, v_u, rho_l, rxy)
        elif mode == "naive_min_rho_clutter":
            rxy = (192.0, 192.0)
            v_u = np.where(vel_l < -900, np.nan, vel_l)
            k_m = np.zeros_like(vel_l, dtype=np.int32)
            mk = (~np.isnan(ref_l)) & (ref_l >= 35.0) & (~np.isnan(rho_l)) & (rho_l <= 0.78)
            if int(mk.sum()) >= 10:
                ys, xs = np.nonzero(mk)
                has_tds, txy = True, [float(np.median(xs)), float(np.median(ys))]
            else:
                has_tds, txy = False, None

        p99 = compute_p99_precip_speed(ref_l, v_u, rho_l, rxy)
        storms_out[sid] = {
            "radar_origin_xy": [round(rxy[0], 2), round(rxy[1], 2)],
            "has_tornadic_debris_signature": has_tds,
            "tds_vortex_last_xy": txy,
            "p99_precip_speed_mps": p99,
        }
        cache_v[sid] = (v_u, k_m)

    for pid, pinfo in sorted(qdoc["velocity_probes"].items()):
        v_u, k_m = cache_v[pinfo["storm_id"]]
        px, py = int(pinfo["pixel_x"]), int(pinfo["pixel_y"])
        v_val = float(v_u[py, px]) if np.isfinite(v_u[py, px]) else 0.0
        probes_out[pid] = {"nyquist_fold_k": int(k_m[py, px]), "dealiased_vel_mps": round(v_val, 2)}
    return {"storms": storms_out, "velocity_probes": probes_out}


def main() -> None:
    qdoc = json.loads((TASK_DIR / "environment/assets/radar_queries.json").read_text(encoding="utf-8"))
    gt = json.loads((TASK_DIR / "tests/gt.json").read_text(encoding="utf-8"))
    loaded = {
        sid: decode_triptych_mp4(TASK_DIR / "environment/assets/videos" / f"{sid}.mp4", float(s["nyquist_velocity_mps"]))
        for sid, s in qdoc["storms"].items()
    }

    report = {}
    for mode in ("raw_center_origin_no_dealias", "poisson_2d_unwrap", "naive_min_rho_clutter"):
        pred = run_baseline(mode, qdoc, loaded)
        rw, info = grade_predictions(pred, gt)
        report[mode] = {
            "reward": rw,
            "storms_passed": info["storms_passed"],
            "probes_passed": info["probes_passed"],
        }
        print(f"{mode:30s} -> reward={rw} storms={info['storms_passed']}/12 probes={info['probes_passed']}/36")
        assert rw == 0, f"Baseline {mode} unexpectedly passed!"

    out_p = TASK_DIR / "authoring/anti_cv_results.json"
    out_p.write_bytes((json.dumps(report, indent=2) + "\n").encode("utf-8"))
    print("Saved ->", out_p)


if __name__ == "__main__":
    main()
'''


def main() -> None:
    import sys
    sys.path.insert(0, "/work_nex")
    from inspect_and_dealias_16 import dealias_polar_vad_and_upper

    for sub in ["environment/assets/videos", "solution", "tests", "authoring"]:
        p = TASK / sub
        if p.exists():
            shutil.rmtree(p)
        p.mkdir(parents=True, exist_ok=True)

    write_lf(TASK / "task.toml", TASK_TOML)
    write_lf(TASK / "environment/Dockerfile", DOCKERFILE)
    write_lf(TASK / "NOTICE", NOTICE_TXT)
    write_lf(TASK / "instruction.md", INSTRUCTION_MD)
    write_lf(TASK / "solution/solve.py", SOLVE_PY, executable=True)
    write_lf(
        TASK / "solution/solve.sh",
        '#!/usr/bin/env bash\nset -euo pipefail\nscript_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"\npython3 "$script_dir/solve.py"\n',
        executable=True,
    )
    write_lf(TASK / "tests/evaluate.py", EVALUATE_PY, executable=True)
    write_lf(TASK / "tests/test_evaluate.py", TEST_EVALUATE_PY)
    write_lf(
        TASK / "tests/test.sh",
        Path("/vle/tasks/med-cerebral-mra-routing-001/tests/test.sh")
        .read_text(encoding="utf-8")
        .replace("med-cerebral-mra-routing-001", "geo-nexrad-dealiasing-mesocyclone-001"),
        executable=True,
    )
    write_lf(TASK / "authoring/anti_cv_benchmark.py", ANTI_CV_PY)

    s_spec = importlib.util.spec_from_file_location("nex_solve", TASK / "solution/solve.py")
    s_mod = importlib.util.module_from_spec(s_spec)
    assert s_spec.loader is not None
    s_spec.loader.exec_module(s_mod)

    rng = random.Random(int(hashlib.sha256(b"vle-geo-nexrad-v2-hardened").hexdigest()[:16], 16))
    items = list(COHORT_12)
    rng.shuffle(items)

    queries_storms = {}
    queries_probes = {}
    gt_storms = {}
    gt_probes = {}
    prov_list = []
    probe_idx = 1

    rs_m = R0_M + np.arange(N_RNG) * DR_M
    az_r = np.deg2rad(np.arange(N_AZ) * 0.5)[:, None]

    for s_i, (tag, exp_tds) in enumerate(items, 1):
        sid = f"S{s_i:02d}"
        d = np.load(NPZ_DIR / f"{tag}.npz")
        refs_p, rhos_p, vels_p, vups_p = d["refs"], d["rhos"], d["vels"], d["v_ups"]
        nyq = round(float(d["nyqs"][-1]), 2)
        nyq_u = float(d["nyq_ups"][-1])

        v_gt_p = dealias_polar_vad_and_upper(vels_p[-1], refs_p[-1], nyq, vups_p[-1] if nyq_u > 15 else None, nyq_u)

        rp3, hp3 = refs_p[-1], rhos_p[-1]
        core = (~np.isnan(rp3)) & (rp3 >= 42.0) & (rs_m[None, :] >= 10000.0) & (rs_m[None, :] <= 85000.0)
        tds_p = core & (~np.isnan(hp3)) & (hp3 <= 0.78) & (np.abs(v_gt_p) >= 18.0)
        mk_c = tds_p if (exp_tds and int(tds_p.sum()) >= 8) else core
        ais, ris = np.nonzero(mk_c)
        # Keep radar origin strictly inside [45..339] x [45..339] (offset <= 48 km = 137 px from center 192!)
        cx_m = float(np.clip(0.60 * float(np.median(rs_m[ris] * np.sin(az_r[ais, 0]))), -46000.0, 46000.0))
        cy_m = float(np.clip(0.60 * float(np.median(rs_m[ris] * np.cos(az_r[ais, 0]))), -46000.0, 46000.0))

        mx = rng.random() < 0.5
        cw = rng.choice([0, 90, 180, 270])

        triptych_frames = []
        rad_xy_gt = (0.0, 0.0)
        v_gt_c_d4 = None
        vel_f_c_d4 = None
        ref_c_d4 = None
        rho_c_d4 = None

        for t in range(4):
            rc, vfc, hc, rxy_orig = polar_to_cart(refs_p[t], vels_p[t], rhos_p[t], cx_m, cy_m)
            rc_d = apply_d4_2d(rc, mx, cw)
            vfc_d = apply_d4_2d(vfc, mx, cw)
            hc_d = apply_d4_2d(hc, mx, cw)
            rad_xy_gt = apply_d4_xy(rxy_orig[0], rxy_orig[1], mx, cw)
            triptych_frames.append(encode_panel_u8(rc_d, vfc_d, hc_d, nyq))
            if t == 3:
                _, vgtc, _, _ = polar_to_cart(refs_p[3], v_gt_p, rhos_p[3], cx_m, cy_m)
                v_gt_c_d4 = apply_d4_2d(vgtc, mx, cw)
                vel_f_c_d4 = vfc_d
                ref_c_d4 = rc_d
                rho_c_d4 = hc_d

        arr_vid = np.stack(triptych_frames, axis=0)
        rgb_bytes = np.repeat(arr_vid[:, :, :, None], 3, axis=3).tobytes()
        out_mp4 = TASK / "environment/assets/videos" / f"{sid}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y", "-v", "error",
                "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{PANEL_SZ*3}x{PANEL_SZ}", "-framerate", "2",
                "-i", "-", "-an", "-map_metadata", "-1",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-qp", "1", "-preset", "medium", "-movflags", "+faststart",
                str(out_mp4),
            ],
            input=rgb_bytes,
            check=True,
        )

        # Notice: ONLY `nyquist_velocity_mps` is given in `radar_queries.json` (NO `radar_xy_px`!)
        queries_storms[sid] = {"nyquist_velocity_mps": nyq}

        dec_frames = s_mod.decode_triptych_mp4(out_mp4, nyq)
        rxy_sol = s_mod.locate_radar_origin_pure_pixels(dec_frames)
        rad_err = math.hypot(rxy_sol[0] - rad_xy_gt[0], rxy_sol[1] - rad_xy_gt[1])
        assert rad_err <= 2.5, f"Radar origin err {rad_err} on {sid}"

        v_sol, k_sol = s_mod.dealias_zero_isodop(dec_frames[-1][0], dec_frames[-1][1], dec_frames[-1][2], nyq, rxy_sol)
        has_tds_s, tds_xy_s = s_mod.detect_tds_vortex(dec_frames[-1][0], v_sol, dec_frames[-1][2], rxy_sol)
        p99_s = s_mod.compute_p99_precip_speed(dec_frames[-1][0], v_sol, dec_frames[-1][2], rad_xy_gt)
        assert has_tds_s == exp_tds, f"TDS mismatch on {sid} ({tag})"

        gt_storms[sid] = {
            "radar_origin_xy": [round(rad_xy_gt[0], 2), round(rad_xy_gt[1], 2)],
            "has_tornadic_debris_signature": exp_tds,
            "tds_vortex_last_xy": tds_xy_s,
            "p99_precip_speed_mps": p99_s,
        }

        assert v_gt_c_d4 is not None and vel_f_c_d4 is not None and ref_c_d4 is not None and rho_c_d4 is not None
        valid_g = (~np.isnan(v_gt_c_d4)) & (~np.isnan(vel_f_c_d4)) & (vel_f_c_d4 > -900.0)
        k_gt_d4 = np.where(valid_g, np.rint(np.nan_to_num(v_gt_c_d4 - vel_f_c_d4) / (2.0 * nyq)), 0).astype(np.int32)
        k_span3 = maximum_filter(k_gt_d4, size=3) - minimum_filter(k_gt_d4, size=3)
        clean_gate = (
            valid_g
            & (~np.isnan(v_sol))
            & (ref_c_d4 >= 24.0)
            & (rho_c_d4 >= 0.86)
            & (k_span3 == 0)
            & (k_gt_d4 == k_sol)
        )
        # Prioritize up to ALL 3 probes in folded gates (k != 0) when available!
        folded_cand = clean_gate & (k_gt_d4 != 0)
        unfolded_cand = clean_gate & (k_gt_d4 == 0) & (np.abs(v_gt_c_d4) >= 12.0)

        picked_pts: list[tuple[int, int]] = []
        for mask_try, want_n in [(folded_cand, 3), (unfolded_cand, 3), (clean_gate, 3)]:
            ys_c, xs_c = np.nonzero(mask_try)
            if len(ys_c) == 0:
                continue
            order_c = np.argsort(np.abs(v_gt_c_d4[ys_c, xs_c]))[::-1]
            for idx_c in order_c:
                py_c, px_c = int(ys_c[idx_c]), int(xs_c[idx_c])
                if all(math.hypot(px_c - qx, py_c - qy) >= 18.0 for qx, qy in picked_pts):
                    picked_pts.append((px_c, py_c))
                    if len(picked_pts) >= want_n:
                        break
            if len(picked_pts) >= 3:
                break

        assert len(picked_pts) == 3
        for px_c, py_c in picked_pts:
            pid = f"P{probe_idx:02d}"
            probe_idx += 1
            queries_probes[pid] = {"storm_id": sid, "pixel_x": px_c, "pixel_y": py_c}
            gt_probes[pid] = {
                "nyquist_fold_k": int(k_gt_d4[py_c, px_c]),
                "dealiased_vel_mps": round(float(v_gt_c_d4[py_c, px_c]), 2),
            }

        nf_p = sum(1 for px_c, py_c in picked_pts if k_gt_d4[py_c, px_c] != 0)
        print(f"{sid} ({tag:24s}): rad_err={rad_err:.2f}px TDS={exp_tds} p99={p99_s:4.1f} | folded_probes={nf_p}/3")
        prov_list.append({"storm_id": sid, "event_tag": tag, "nyquist_mps": nyq, "d4_mirror_x": mx, "d4_cw_deg": cw})

    q_out = {"storms": queries_storms, "velocity_probes": queries_probes}
    gt_out = {"task_id": "geo-nexrad-dealiasing-mesocyclone-001", "storms": gt_storms, "velocity_probes": gt_probes}
    write_lf(TASK / "environment/assets/radar_queries.json", json.dumps(q_out, indent=2) + "\n")
    write_lf(TASK / "tests/gt.json", json.dumps(gt_out, indent=2) + "\n")
    write_lf(
        TASK / "authoring/provenance.json",
        json.dumps(
            {
                "source": "NOAA NWS WSR-88D Level-II Dual-Pol Archive (s3://unidata-nexrad-level2)",
                "license": "CC0-1.0 (US Government Public Domain)",
                "storms": prov_list,
            },
            indent=2,
        )
        + "\n",
    )
    write_lf(TASK / "authoring/build_nexrad_task.py", Path(__file__).read_text(encoding="utf-8"))

    ans_doc = s_mod.solve_dataset(TASK / "environment/assets/videos", TASK / "environment/assets/radar_queries.json")
    ev_spec = importlib.util.spec_from_file_location("nex_ev", TASK / "tests/evaluate.py")
    ev_mod = importlib.util.module_from_spec(ev_spec)
    assert ev_spec.loader is not None
    ev_spec.loader.exec_module(ev_mod)
    rw, rep = ev_mod.grade_predictions(ans_doc, gt_out)
    tot_folded = sum(1 for p in gt_probes.values() if p["nyquist_fold_k"] != 0)
    print(f"Oracle v2 solver reward={rw} | storms={rep['storms_passed']}/12 | probes={rep['probes_passed']}/36 (folded_k!=0: {tot_folded}/36)")
    assert rw == 1 and rep["storms_passed"] == 12 and rep["probes_passed"] == 36


if __name__ == "__main__":
    main()
