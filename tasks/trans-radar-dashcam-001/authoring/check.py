#!/usr/bin/env python3
"""Comprehensive classical CV, IPM, seam, keypoint, oracle-ridge, and 2D FFT red-team audit.

Runs directly on the built PNG assets under `environment/assets/{cam,radar}/` and `tests/gt.json`
(with optional raw Boreas source directory for the mandatory Radar<->Radar 80.7-deg wedge self-check).
"""

from __future__ import annotations

import argparse
import json
import math
import struct
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

TASK_DIR = Path(__file__).resolve().parent.parent


def ang_err(a: float, b: float, mod: float = 360.0) -> float:
    d = abs((a - b) % mod)
    return min(d, mod - d)


def to_cw_up_polar(img_u8: np.ndarray, n_az: int = 360, n_r: int = 150, max_r_m: float = 75.0) -> np.ndarray:
    sz = img_u8.shape[0]
    c = (sz - 1) / 2.0
    az = np.deg2rad(np.arange(n_az, dtype=np.float32))[:, None]
    rr = np.linspace(0.0, max_r_m, n_r, dtype=np.float32)[None, :] / max_r_m * c
    mx = (c + rr * np.sin(az)).astype(np.float32)
    my = (c - rr * np.cos(az)).astype(np.float32)
    return cv2.remap(img_u8.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0.0)


def wedge_ncc_all(templates: np.ndarray, targets_pol: np.ndarray, r_slice: slice) -> tuple[np.ndarray, np.ndarray]:
    n, k_az, k_r = templates.shape
    half = k_az // 2
    t_arr = targets_pol[:, :, r_slice]
    t2 = t_arr * t_arr
    m_ker = np.zeros((360, k_r), dtype=np.float64)
    for k in range(k_az):
        m_ker[(k - half) % 360, :] = 1.0
    fm = np.fft.rfft(m_ker, axis=0)
    area = float(k_az * k_r)
    ft = np.fft.rfft(t_arr, axis=1)
    t_sq = np.zeros((n, 360), dtype=np.float64)
    for j in range(n):
        s1 = np.fft.irfft(np.sum(ft[j] * np.conj(fm), axis=1), n=360)
        s2 = np.fft.irfft(np.sum(np.fft.rfft(t2[j], axis=0) * np.conj(fm), axis=1), n=360)
        t_sq[j] = np.maximum(s2 - (s1 * s1) / area, 1e-6)
    sc = np.zeros((n, n), dtype=np.float64)
    ang = np.zeros((n, n), dtype=np.float64)
    for i in range(n):
        q = templates[i].astype(np.float64)
        q = q - q.mean()
        qn = math.sqrt(float(np.sum(q * q)) + 1e-9)
        qp = np.zeros((360, k_r), dtype=np.float64)
        for k in range(k_az):
            qp[(k - half) % 360, :] = q[k]
        fq = np.fft.rfft(qp, axis=0)
        for j in range(n):
            ncc = np.fft.irfft(np.sum(ft[j] * np.conj(fq), axis=1), n=360) / (qn * np.sqrt(t_sq[j]))
            best = int(np.argmax(ncc))
            sc[i, j] = float(ncc[best])
            ang[i, j] = float(best)
    return sc, ang


def eval_hungarian(sc: np.ndarray, ang: np.ndarray, gt_rad_idx: list[int], gt_hdg: list[float], tol: float):
    ri, cj = linear_sum_assignment(-sc)
    id_ok = sum(1 for r, c in zip(ri, cj) if c == gt_rad_idx[r])
    full_ok = sum(
        1 for r, c in zip(ri, cj) if c == gt_rad_idx[r] and ang_err(float(ang[r, c]), gt_hdg[r]) <= tol
    )
    o_id_ok = sum(1 for i in range(len(gt_rad_idx)) if ang_err(float(ang[i, gt_rad_idx[i]]), gt_hdg[i]) <= tol)
    max_diag_err = max(ang_err(float(ang[i, gt_rad_idx[i]]), gt_hdg[i]) for i in range(len(gt_rad_idx)))
    return id_ok, full_ok, o_id_ok, max_diag_err


def cam_feat(bgr: np.ndarray, mode: str) -> np.ndarray:
    g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
    if mode == "gray":
        return g
    if mode == "inv_gray":
        return 1.0 - g
    if mode == "sobel":
        return np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))
    if mode == "canny":
        return cv2.Canny((g * 255).astype(np.uint8), 50, 140).astype(np.float32) / 255.0
    if mode == "road_inv":
        hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
        grad = np.hypot(cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))
        return grad + 0.5 * (hsv[:, :, 1] / 255.0) + 0.5 * np.abs(hsv[:, :, 2] / 255.0 - 0.45)
    if mode == "local_z":
        return np.abs(g - cv2.GaussianBlur(g, (0, 0), 9.0))
    raise ValueError(mode)


def check_png_chunks(paths: list[Path]) -> int:
    bad = 0
    forbidden = {b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"}
    for p in paths:
        raw = p.read_bytes()
        pos = 8
        while pos + 8 <= len(raw):
            length, ctype = struct.unpack(">I4s", raw[pos : pos + 8])
            if ctype in forbidden:
                bad += 1
            pos += 12 + length
    return bad


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=None, type=Path, help="Optional raw Boreas directory for Radar<->Radar self-check")
    args = ap.parse_args()

    gt = json.loads((TASK_DIR / "tests" / "gt.json").read_text(encoding="utf-8"))
    tol = float(gt["tolerance"]["heading_deg"])
    hfov_deg = float(gt["camera_hfov_deg"])
    cam_ids = sorted(gt["alignments"].keys())
    rad_ids = sorted(v["radar_id"] for v in gt["alignments"].values())
    rad_pos = {rid: i for i, rid in enumerate(rad_ids)}
    gt_rad_idx = [rad_pos[gt["alignments"][cid]["radar_id"]] for cid in cam_ids]
    gt_hdg = [float(gt["alignments"][cid]["heading_deg"]) for cid in cam_ids]
    n = len(cam_ids)

    cam_paths = [TASK_DIR / "environment" / "assets" / "cam" / f"{cid}.png" for cid in cam_ids]
    rad_paths = [TASK_DIR / "environment" / "assets" / "radar" / f"{rid}.png" for rid in rad_ids]
    bad_chunks = check_png_chunks(cam_paths + rad_paths)
    print(f"[META] Stripped PNG metadata audit: {bad_chunks} forbidden chunks across {len(cam_paths) + len(rad_paths)} files")
    assert bad_chunks == 0

    cams = [cv2.imread(str(p), cv2.IMREAD_COLOR) for p in cam_paths]
    rads = [cv2.imread(str(p), cv2.IMREAD_GRAYSCALE) for p in rad_paths]
    pol_rot = np.stack([to_cw_up_polar(r) for r in rads], axis=0)

    # Approximate camera intrinsics from public HFOV (80.72 deg at 960x696)
    h_img, w_img = cams[0].shape[:2]
    fx_s = (w_img / 2.0) / math.tan(math.radians(hfov_deg / 2.0))
    fy_s = fx_s
    cx_s, cy_s = w_img / 2.0, h_img * 0.588  # matches Boreas cy=1045.27 / 1776

    # [0] Mandatory Radar<->Radar 80.7 deg Wedge Self-Check (using build.py unrotated renders if --src given)
    if args.src is not None:
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import build as bld

        manifest = json.loads((TASK_DIR / "authoring" / "pool_manifest.json").read_text(encoding="utf-8"))
        rt, re, rn, rh = bld.load_poses(args.src / "applanix" / "radar_poses.csv")
        T_rl = np.loadtxt(args.src / "calib" / "T_radar_lidar.txt")
        T_cl = np.loadtxt(args.src / "calib" / "T_camera_lidar.txt")
        fwd = (T_rl @ np.linalg.inv(T_cl))[:3, 2]
        cam_az = math.atan2(float(fwd[1]), float(fwd[0]))
        unr_pol = []
        for item in manifest["items"]:
            u8, _ = bld.render_radar_bev(
                args.src, rt, re, rn, rh, cam_az,
                int(item["radar_pose_index"]), float(item["camera_timestamp_us"]),
                0.0, (float(item["phi_seam_deg"]) + 137.0) % 360.0,
            )
            unr_pol.append(to_cw_up_polar(u8))
        unr_pol_arr = np.stack(unr_pol, axis=0)
        half_fov = int(round(hfov_deg / 2.0))
        idx_w = np.arange(-half_fov, half_fov + 1) % 360
        r_sl = slice(10, 144)
        sc0, ang0 = wedge_ncc_all(unr_pol_arr[:, idx_w, :][:, :, r_sl], pol_rot, r_sl)
        id0, full0, o0, merr0 = eval_hungarian(sc0, ang0, gt_rad_idx, gt_hdg, tol)
        print(f"[0] MANDATORY Radar<->Radar 80.7deg Wedge Self-Check: ID={id0}/{n}, FULL(<={tol:.0f}deg)={full0}/{n}, max_err={merr0:.2f} deg")
        assert id0 == n and full0 == n and merr0 < 2.0

    # [F1] Sweep-Seam Angular Discontinuity Attack
    seam_hits = 0
    for i in range(n):
        p = pol_rot[gt_rad_idx[i], :, 12:142]
        grad = np.mean(np.abs(p - np.roll(p, 1, axis=0)), axis=1)
        if ang_err(float(np.argmax(grad)), gt_hdg[i]) <= tol:
            seam_hits += 1
    print(f"[F1] Sweep-Seam Discontinuity Attack (oracleID): {seam_hits}/{n} (chance=0.8/{n})")

    # [F2] Dark-Corridor Road-Axis Heuristic (oracleID)
    best_dc360, best_dc180 = 0, 0
    for r0, r1, w in [(12, 80, 11), (12, 110, 17), (16, 130, 25)]:
        h360 = h180 = 0
        for i in range(n):
            prof = np.mean(pol_rot[gt_rad_idx[i], :, r0:r1], axis=1)
            ker = np.ones(w) / w
            sm = np.convolve(np.concatenate([prof[-w:], prof, prof[:w]]), ker, mode="same")[w:-w]
            pred = float(np.argmin(sm))
            if ang_err(pred, gt_hdg[i], 360.0) <= tol:
                h360 += 1
            if ang_err(pred, gt_hdg[i], 180.0) <= tol:
                h180 += 1
        best_dc360 = max(best_dc360, h360)
        best_dc180 = max(best_dc180, h180)
    print(f"[F2] Dark-Corridor Road-Axis Heuristic (oracleID): mod360={best_dc360}/{n}, mod180={best_dc180}/{n}")

    # [F3] Multi-Config Flat-Ground IPM (108 configs)
    modes = ["gray", "inv_gray", "sobel", "canny", "road_inv", "local_z"]
    cfeats = {m: [cam_feat(c, m) for c in cams] for m in modes}
    best_ipm = (0, 0, 0, "")
    n_ipm = 0
    for h_cam in (1.6, 2.0, 2.5):
        for pitch_deg in (-2.0, 0.0, +2.0):
            p = math.radians(pitch_deg)
            cp, sp = math.cos(p), math.sin(p)
            for r0, r1 in ((12, 90), (16, 130)):
                az_r = np.deg2rad(np.arange(-40, 41, dtype=np.float32))[:, None]
                rr_m = np.arange(r0, r1, dtype=np.float32)[None, :] * 0.5
                Xg = rr_m * np.sin(az_r)
                Zg = rr_m * np.cos(az_r)
                Yg = np.full_like(Xg, h_cam)
                Yc = cp * Yg - sp * Zg
                Zc = sp * Yg + cp * Zg
                u = (fx_s * (Xg / np.maximum(Zc, 0.5)) + cx_s).astype(np.float32)
                v = (fy_s * (Yc / np.maximum(Zc, 0.5)) + cy_s).astype(np.float32)
                val = (u >= 0) & (u < w_img) & (v >= 0) & (v < h_img) & (Zc > 1.0)
                for m in modes:
                    tmps = []
                    for i in range(n):
                        w_im = cv2.remap(cfeats[m][i], u, v, cv2.INTER_LINEAR)
                        w_im = np.where(val, w_im, w_im[val].mean())
                        tmps.append(w_im)
                    sc, ang = wedge_ncc_all(np.stack(tmps), pol_rot, slice(r0, r1))
                    id_ok, full_ok, o_ok, _ = eval_hungarian(sc, ang, gt_rad_idx, gt_hdg, tol)
                    n_ipm += 1
                    if (full_ok, id_ok, o_ok) > best_ipm[:3]:
                        best_ipm = (full_ok, id_ok, o_ok, f"h={h_cam} p={pitch_deg:+.0f} r={r0/2:.0f}-{r1/2:.0f}m {m}")
    print(f"[F3] Flat-Ground IPM ({n_ipm} configs): PEAK FULL={best_ipm[0]}/{n}, ID={best_ipm[1]}/{n}, oracleID={best_ipm[2]}/{n}  [{best_ipm[3]}]")

    # [F4] 1D Azimuthal Skyline / Edge / Road-Openness Sweep (36 configs)
    az_r1 = np.deg2rad(np.arange(-40, 41, dtype=np.float32))
    xs = np.clip(np.round(cx_s + fx_s * np.tan(az_r1)).astype(int), 0, w_img - 1)

    def prof1d(bgr: np.ndarray, cmode: str) -> np.ndarray:
        g = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
        if cmode == "horizon_edge":
            return np.abs(cv2.Sobel(g[int(h_img * 0.30) : int(h_img * 0.65)], cv2.CV_32F, 1, 0, ksize=3))[:, xs].mean(axis=0)
        if cmode == "sky_height":
            return 1.0 - (g[: int(h_img * 0.60)] > 0.62).astype(np.float32)[:, xs].mean(axis=0)
        if cmode == "lower_dark":
            return 1.0 - g[int(h_img * 0.50) : int(h_img * 0.90), xs].mean(axis=0)
        if cmode == "mid_grad":
            sub = g[int(h_img * 0.35) : int(h_img * 0.75)]
            return np.hypot(cv2.Sobel(sub, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(sub, cv2.CV_32F, 0, 1, ksize=3))[:, xs].mean(axis=0)
        if cmode == "lower_var":
            return g[int(h_img * 0.45) : int(h_img * 0.85), xs].std(axis=0)
        gy = np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3))
        out = np.zeros(len(xs), dtype=np.float32)
        for k, x in enumerate(xs):
            col = gy[int(h_img * 0.40) : int(h_img * 0.92), x][::-1]
            hits = np.where(col > 0.18)[0]
            out[k] = -(float(hits[0]) if len(hits) else float(len(col)))
        return out

    best_1d = (0, 0, 0, "")
    n_1d = 0
    for cmode in ("horizon_edge", "sky_height", "lower_dark", "mid_grad", "lower_var", "road_openness"):
        cp_arr = np.stack([prof1d(c, cmode) for c in cams], axis=0)[:, :, None]
        for rname, r0, r1, agg in (
            ("mean_6_45m", 12, 90, "mean"),
            ("mean_10_65m", 20, 130, "mean"),
            ("max_6_55m", 12, 110, "max"),
            ("first_hit", 10, 130, "first"),
            ("p90_6_65m", 12, 130, "p90"),
            ("mean_6_25m", 12, 50, "mean"),
        ):
            rp = np.zeros((n, 360, 1), dtype=np.float32)
            for j in range(n):
                b = pol_rot[j, :, r0:r1]
                if agg == "mean":
                    rp[j, :, 0] = b.mean(axis=1)
                elif agg == "max":
                    rp[j, :, 0] = b.max(axis=1)
                elif agg == "p90":
                    rp[j, :, 0] = np.percentile(b, 90, axis=1)
                else:
                    for a in range(360):
                        hits = np.where(b[a] > 140.0)[0]
                        rp[j, a, 0] = -(float(hits[0]) if len(hits) else float(b.shape[1]))
            sc, ang = wedge_ncc_all(cp_arr, rp, slice(0, 1))
            id_ok, full_ok, o_ok, _ = eval_hungarian(sc, ang, gt_rad_idx, gt_hdg, tol)
            n_1d += 1
            if (full_ok, id_ok, o_ok) > best_1d[:3]:
                best_1d = (full_ok, id_ok, o_ok, f"{cmode} vs {rname}")
    print(f"[F4] 1D Azimuthal Sweep ({n_1d} configs): PEAK FULL={best_1d[0]}/{n}, ID={best_1d[1]}/{n}, oracleID={best_1d[2]}/{n}  [{best_1d[3]}]")

    # [F5] SIFT & ORB Keypoint IPM<->Radar
    yy, xx = np.mgrid[0:256, 0:256].astype(np.float32)
    Zg = (255.0 - yy) * (50.0 / 255.0) + 3.0
    Xg = (xx - 127.5) * (50.0 / 255.0)
    u_kp = (fx_s * (Xg / Zg) + cx_s).astype(np.float32)
    v_kp = (fy_s * (2.0 / Zg) + cy_s).astype(np.float32)
    for det_name in ("SIFT", "ORB"):
        det = cv2.SIFT_create(nfeatures=500) if det_name == "SIFT" else cv2.ORB_create(nfeatures=500)
        bf = cv2.BFMatcher(cv2.NORM_L2 if det_name == "SIFT" else cv2.NORM_HAMMING)
        dc = [det.detectAndCompute(cv2.remap(cv2.cvtColor(c, cv2.COLOR_BGR2GRAY), u_kp, v_kp, cv2.INTER_LINEAR), None)[1] for c in cams]
        dr = [det.detectAndCompute(r, None)[1] for r in rads]
        sc = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                if dc[i] is None or dr[j] is None or len(dc[i]) < 2 or len(dr[j]) < 2:
                    continue
                ms = bf.knnMatch(dc[i], dr[j], k=2)
                sc[i, j] = sum(1 for pr in ms if len(pr) == 2 and pr[0].distance < 0.75 * pr[1].distance)
        ri, cj = linear_sum_assignment(-sc)
        id_ok = sum(1 for r, c in zip(ri, cj) if c == gt_rad_idx[r])
        print(f"[F5] {det_name} Keypoints IPM<->Radar: ID={id_ok}/{n} (max ratio-test matches={int(sc.max())})")

    # [F6] Global Clutter/Openness Descriptor Hungarian
    c_glob = np.array(
        [[cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).mean(), cv2.cvtColor(c, cv2.COLOR_BGR2GRAY).std(), cv2.Canny(c, 50, 140).mean(), (cv2.cvtColor(c, cv2.COLOR_BGR2GRAY)[:300] > 160).mean()] for c in cams],
        dtype=np.float64,
    )
    r_glob = np.array(
        [[pol_rot[i, :, 10:140].mean(), pol_rot[i, :, 10:140].std(), (pol_rot[i, :, 10:140] > 120).mean(), (pol_rot[i, :, 10:140] < 30).mean()] for i in range(n)],
        dtype=np.float64,
    )
    cz = (c_glob - c_glob.mean(0)) / (c_glob.std(0) + 1e-6)
    rz = (r_glob - r_glob.mean(0)) / (r_glob.std(0) + 1e-6)
    best_g = 0
    for sgn in (1.0, -1.0):
        ri, cj = linear_sum_assignment(-(sgn * (cz @ rz.T)))
        best_g = max(best_g, sum(1 for r, c in zip(ri, cj) if c == gt_rad_idx[r]))
    print(f"[F6] Global Clutter/Openness Descriptor Hungarian: ID={best_g}/{n}")

    # [FFT] Forensic 2D FFT Orientation Audit on built PNGs
    sz = rads[0].shape[0]
    c0 = (sz - 1) / 2.0
    yy2, xx2 = np.mgrid[0:sz, 0:sz]
    win = np.clip((210.0 - np.hypot(xx2 - c0, yy2 - c0)) / 20.0, 0.0, 1.0)
    fx_g, fy_g = np.meshgrid(np.fft.fftshift(np.fft.fftfreq(sz)), np.fft.fftshift(np.fft.fftfreq(sz)))
    fr = np.hypot(fx_g, fy_g)
    fang = np.mod(np.rad2deg(np.arctan2(fx_g, -fy_g)), 90.0)
    r_psd = (fr >= 0.04) & (fr <= 0.18)
    r_hf = (fr >= 0.30) & (fr <= 0.46)
    bins = np.linspace(0, 90, 91)
    ce_list, pe_list = [], []
    for i in range(n):
        im = rads[gt_rad_idx[i]]
        x = (im.astype(np.float64) - im.mean()) * win
        mag = np.abs(np.fft.fftshift(np.fft.fft2(x)))
        p_psd = float(np.argmax(np.histogram(fang[r_psd], bins=bins, weights=mag[r_psd])[0])) + 0.5
        p_hf = float(np.argmax(np.histogram(fang[r_hf], bins=bins, weights=mag[r_hf])[0])) + 0.5
        pe_list.append(ang_err(p_psd, gt_hdg[i], 90.0))
        ce_list.append(ang_err(p_hf, gt_hdg[i], 90.0))
    print(f"[FFT] Forensic 2D FFT Orientation Audit on built PNGs (N={n}, chance=22.50 deg):")
    print(f"      HF_cyclo_err90 = {np.mean(ce_list):.2f} deg (hits<=12deg: {sum(e <= 12 for e in ce_list)}/{n})")
    print(f"      PSD_err90      = {np.mean(pe_list):.2f} deg (hits<=12deg: {sum(e <= 12 for e in pe_list)}/{n})")


if __name__ == "__main__":
    main()
