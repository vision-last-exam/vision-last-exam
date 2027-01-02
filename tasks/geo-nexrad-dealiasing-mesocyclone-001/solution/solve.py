#!/usr/bin/env python3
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
