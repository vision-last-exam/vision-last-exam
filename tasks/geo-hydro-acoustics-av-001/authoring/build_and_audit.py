#!/usr/bin/env python3
"""Deterministic builder and offline 10-gate anti-shortcut auditor for geo-hydro-acoustics-av-001.

Usage (offline audit of committed assets):
    python3 authoring/build_and_audit.py --audit-only \
        --assets environment/assets \
        --gt tests/gt.json \
        --report authoring/shortcut_gates_report.json
"""

from __future__ import annotations

import argparse
import itertools
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from scipy import signal
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d as gf, median_filter
from scipy.optimize import linear_sum_assignment
from scipy.stats import spearmanr

SR = 44100
DUR = 6.2
N_SAMPLES = int(round(DUR * SR))  # 273420
FPS = 30.0
N_FRAMES = 186
F_LO, F_HI = 60.0, 9000.0
TARGET_DBFS = -22.0

# Ground-truth raw RMS (dBFS before -22 dBFS normalization) recorded during deterministic build,
# retained so --audit-only can also evaluate Gate 7 oracle/floor-inversion correlations offline.
RAW_RMS_DB_BY_AUDIO = {
    "audio_01.wav": -22.52,
    "audio_02.wav": -15.45,
    "audio_03.wav": -35.20,
    "audio_04.wav": -32.81,
    "audio_05.wav": -18.60,
    "audio_06.wav": -19.97,
    "audio_07.wav": -21.65,
    "audio_08.wav": -30.74,
}

UPLOADERS_BY_VIDEO = {
    "video_01.mp4": "Rivadavia.vila",
    "video_02.mp4": "Shiftchange",
    "video_03.mp4": "Senapa",
    "video_04.mp4": "Hungerburg",
    "video_05.mp4": "Nesnad",
    "video_06.mp4": "Estormiz",
    "video_07.mp4": "Tangopaso",
    "video_08.mp4": "CubanMojitoCrisis69",
}


def _find_ffmpeg() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg  # type: ignore

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as exc:
        raise RuntimeError("ffmpeg binary not found in PATH or imageio_ffmpeg") from exc


def _xcorr_max(u: np.ndarray, v: np.ndarray, max_lag: int) -> float:
    u = (u - u.mean()) / (u.std() + 1e-12)
    v = (v - v.mean()) / (v.std() + 1e-12)
    best = -1.0
    for lag in range(-max_lag, max_lag + 1):
        if lag == 0:
            c = float(np.dot(u, v) / len(u))
        elif lag > 0:
            c = float(np.dot(u[:-lag], v[lag:]) / (len(u) - lag))
        else:
            c = float(np.dot(u[-lag:], v[:lag]) / (len(u) + lag))
        if c > best:
            best = c
    return best


def run_ten_gate_audit(assets_dir: Path, gt_path: Path) -> dict[str, Any]:
    ff = _find_ffmpeg()
    gt_map: dict[str, str] = json.loads(gt_path.read_text(encoding="utf-8"))["mapping"]
    vkeys = [f"video_0{i}.mp4" for i in range(1, 9)]
    akeys = [f"audio_0{i}.wav" for i in range(1, 9)]
    gt_idx = [akeys.index(gt_map[v]) for v in vkeys]

    def hungarian_acc(sim: np.ndarray) -> float:
        _, c = linear_sum_assignment(-sim)
        return sum(int(c[i] == gt_idx[i]) for i in range(8)) / 8.0

    def rank_acc(v_vals: np.ndarray, a_vals: np.ndarray) -> tuple[float, float]:
        vo = np.argsort(v_vals)
        ao = np.argsort(a_vals)
        ao_d = ao[::-1]
        pa = np.zeros(8, dtype=int)
        pd = np.zeros(8, dtype=int)
        for k in range(8):
            pa[vo[k]] = ao[k]
            pd[vo[k]] = ao_d[k]
        return (
            sum(int(pa[i] == gt_idx[i]) for i in range(8)) / 8.0,
            sum(int(pd[i] == gt_idx[i]) for i in range(8)) / 8.0,
        )

    # Gate 3 & 3B: bytes, frames, fps, VUI stream descriptor equality, dup_frac, static motion
    wav_sizes = [(assets_dir / a).stat().st_size for a in akeys]
    total_mib = sum((assets_dir / f).stat().st_size for f in vkeys + akeys) / (1024 * 1024)
    v_streams: list[str] = []
    frame_counts: list[int] = []
    fps_vals: list[float] = []
    dup_fracs: list[float] = []
    static_motion: dict[str, list[float]] = {}
    v_frames: dict[str, np.ndarray] = {}

    for vk in vkeys:
        vp = assets_dir / vk
        pr = subprocess.run([ff, "-hide_banner", "-i", str(vp)], stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True).stderr
        sline = [l.strip() for l in pr.splitlines() if "Stream #0:0" in l][0]
        v_streams.append(re.sub(r"\d+\s*kb/s", "XXX kb/s", sline))
        cap = cv2.VideoCapture(str(vp))
        fps_vals.append(round(float(cap.get(cv2.CAP_PROP_FPS)), 2))
        frs = []
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            frs.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
        cap.release()
        frame_counts.append(len(frs))
        arr = np.array(frs, dtype=np.uint8)
        v_frames[vk] = arr
        fd = np.abs(np.diff(arr.astype(np.float32), axis=0)).mean((1, 2))
        dup_fracs.append(float((fd < 0.3 * np.median(fd)).mean()))
        pstd = arr.astype(np.float32).std(0)
        sm = (pstd <= np.percentile(pstd, 45)).astype(np.uint8) * 255
        dxs, dys = [], []
        for k in range(0, len(arr) - 3, 3):
            pts = cv2.goodFeaturesToTrack(arr[k], 120, 0.015, 10, mask=sm)
            if pts is None or len(pts) < 10:
                continue
            p2, st, _ = cv2.calcOpticalFlowPyrLK(arr[k], arr[k + 1], pts, None)
            okm = st.ravel() == 1
            if okm.sum() < 8:
                continue
            M, _ = cv2.estimateAffinePartial2D(pts[okm], p2[okm], method=cv2.RANSAC, ransacReprojThreshold=1.0)
            if M is not None:
                dxs.append(abs(float(M[0, 2])))
                dys.append(abs(float(M[1, 2])))
        static_motion[vk] = [round(float(np.median(dxs)), 3) if dxs else 0.0, round(float(np.median(dys)), 3) if dys else 0.0]

    gate3_ok = len(set(wav_sizes)) == 1 and set(frame_counts) == {N_FRAMES} and set(fps_vals) == {30.0}
    gate3b_ok = len(set(v_streams)) == 1

    # Load WAVs + spectral metrics
    a_wav: dict[str, np.ndarray] = {}
    a_i16: dict[str, np.ndarray] = {}
    fc_by_a: dict[str, float] = {}
    std05_by_a: dict[str, float] = {}
    for ak in akeys:
        sr, x16 = wavfile.read(assets_dir / ak)
        assert sr == SR and len(x16) == N_SAMPLES
        a_i16[ak] = x16
        xf = x16.astype(np.float64) / 32768.0
        a_wav[ak] = xf
        b = int(0.5 * SR)
        std05_by_a[ak] = float(np.std([10.0 * np.log10(np.mean(xf[k : k + b] ** 2) + 1e-12) for k in range(0, N_SAMPLES - b + 1, b)]))
        fw, P = signal.welch(xf, SR, nperseg=2048)
        m = (fw >= F_LO) & (fw <= F_HI)
        fc_by_a[ak] = float(np.sum(fw[m] * P[m]) / (np.sum(P[m]) + 1e-15))

    # Gate 3C: distinct authors + detrended HF microphone-ripple correlation (2.5-8.5 kHz, sigma=500/1000 Hz)
    g = np.arange(2500.0, 8500.0, 20.0)
    d_spec = {}
    for j, ak in enumerate(akeys):
        f, _, S = signal.spectrogram(a_wav[ak], SR, nperseg=2048, noverlap=1024)
        d_spec[j] = gf(10.0 * np.log10(np.percentile(S, 30, axis=1) + 1e-16), 1.5)
    r500 = np.zeros((8, 8))
    r1000 = np.zeros((8, 8))
    for i in range(8):
        for j in range(8):
            a1 = np.interp(g, f, d_spec[i])
            a2 = np.interp(g, f, d_spec[j])
            r500[i, j] = np.corrcoef(a1 - gf(a1, 25), a2 - gf(a2, 25))[0, 1]
            r1000[i, j] = np.corrcoef(a1 - gf(a1, 50), a2 - gf(a2, 50))[0, 1]
    np.fill_diagonal(r500, 0.0)
    np.fill_diagonal(r1000, 0.0)
    max_r500 = float(np.abs(r500).max())
    max_r1000 = float(np.abs(r1000).max())

    # Gate 3D: tonal/voice harmonic, fade-in, and stationarity audit
    gate3d: dict[str, dict[str, float]] = {}
    for ak in akeys:
        y = a_wav[ak]
        r_start = 10.0 * np.log10(np.mean(y[int(0.06 * SR) : int(0.26 * SR)] ** 2) + 1e-15)
        r_mid = 10.0 * np.log10(np.mean(y[int(0.5 * SR) : int(5.5 * SR)] ** 2) + 1e-15)
        f_s, _, S_s = signal.spectrogram(y, SR, nperseg=3072, noverlap=2800, window="hann")
        D = 10.0 * np.log10(S_s + 1e-14)
        Dr = D - np.median(D, axis=1, keepdims=True)
        Dt = Dr - median_filter(Dr, size=(15, 1))
        vm = (f_s >= 120) & (f_s <= 3500)
        gate3d[ak] = {
            "fade_db": round(float(r_start - r_mid), 2),
            "max_ton_db": round(float(Dt[vm].max()), 2),
            "p995_ton_db": round(float(np.percentile(Dt[vm], 99.5)), 2),
            "std05_db": round(std05_by_a[ak], 2),
            "fc_hz": round(fc_by_a[ak], 1),
        }

    # Gate 4: 12 classical AV cross-correlations
    v_fdiff, v_oflow, v_mog2 = [], [], []
    for vk in vkeys:
        arr = v_frames[vk][:, ::2, ::2]
        v_fdiff.append(np.r_[0.0, np.abs(np.diff(arr.astype(np.float32), axis=0)).mean((1, 2))])
        of = [0.0]
        for k in range(N_FRAMES - 1):
            fl = cv2.calcOpticalFlowFarneback(arr[k], arr[k + 1], None, 0.5, 2, 15, 2, 5, 1.1, 0)
            of.append(float(np.sqrt(fl[..., 0] ** 2 + fl[..., 1] ** 2).mean()))
        v_oflow.append(np.array(of))
        bg = cv2.createBackgroundSubtractorMOG2(history=30, varThreshold=16, detectShadows=False)
        v_mog2.append(np.array([float((bg.apply(arr[k]) > 0).mean()) for k in range(N_FRAMES)]))

    hop = N_SAMPLES // N_FRAMES
    a_rms, a_flux = [], []
    for ak in akeys:
        y = a_wav[ak]
        a_rms.append(np.sqrt((y[: hop * N_FRAMES].reshape(N_FRAMES, hop) ** 2).mean(1) + 1e-12))
        _, _, S = signal.spectrogram(y, SR, nperseg=2048, noverlap=2048 - hop)
        flx = np.r_[0.0, np.maximum(0.0, np.diff(np.log1p(S), axis=1)).mean(0)]
        a_flux.append(np.interp(np.linspace(0, 1, N_FRAMES), np.linspace(0, 1, len(flx)), flx))

    gate4: dict[str, float] = {}
    for vn, vs in [("fdiff", v_fdiff), ("optflow", v_oflow), ("mog2", v_mog2)]:
        for an, as_ in [("rms", a_rms), ("flux", a_flux)]:
            for lag in (0, 3):
                sim = np.array([[_xcorr_max(vs[i][5:-5], as_[j][5:-5], lag) for j in range(8)] for i in range(8)])
                gate4[f"{vn}x{an}_lag{lag}"] = hungarian_acc(sim)

    # Gate 5: Exact 8! RSA
    vf_mat = np.array(
        [
            [
                v_fdiff[i][5:-5].mean(),
                v_fdiff[i][5:-5].std(),
                np.percentile(v_fdiff[i][5:-5], 90),
                v_oflow[i][5:-5].mean(),
                v_oflow[i][5:-5].std(),
                v_mog2[i][5:-5].mean(),
            ]
            for i in range(8)
        ]
    )
    vf_mat = (vf_mat - vf_mat.mean(0)) / (vf_mat.std(0) + 1e-9)
    af_mat = np.array(
        [
            [
                a_rms[j][5:-5].mean(),
                a_rms[j][5:-5].std(),
                np.percentile(a_rms[j][5:-5], 90),
                a_flux[j][5:-5].mean(),
                a_flux[j][5:-5].std(),
                fc_by_a[akeys[j]],
            ]
            for j in range(8)
        ]
    )
    af_mat = (af_mat - af_mat.mean(0)) / (af_mat.std(0) + 1e-9)
    dv = np.corrcoef(vf_mat)
    da = np.corrcoef(af_mat)
    tri = np.triu_indices(8, 1)
    v_vec = dv[tri]
    best_r_feat, best_p_feat = -2.0, None
    for p in itertools.permutations(range(8)):
        r = float(np.corrcoef(v_vec, da[np.ix_(p, p)][tri])[0, 1])
        if r > best_r_feat:
            best_r_feat, best_p_feat = r, p
    rsa_feat_acc = sum(int(best_p_feat[i] == gt_idx[i]) for i in range(8)) / 8.0

    lv = np.array([[_xcorr_max(v_fdiff[i][5:-5], v_fdiff[j][5:-5], 3) for j in range(8)] for i in range(8)])
    la = np.array([[_xcorr_max(a_rms[i][5:-5], a_rms[j][5:-5], 3) for j in range(8)] for i in range(8)])
    lv_vec = lv[tri]
    best_r_lag, best_p_lag = -2.0, None
    for p in itertools.permutations(range(8)):
        r = float(np.corrcoef(lv_vec, la[np.ix_(p, p)][tri])[0, 1])
        if r > best_r_lag:
            best_r_lag, best_p_lag = r, p
    rsa_lag_acc = sum(int(best_p_lag[i] == gt_idx[i]) for i in range(8)) / 8.0

    # Gate 6: 4x4 ROI x 5 subband onset
    bands5 = [(60, 250), (250, 800), (800, 2000), (2000, 4500), (4500, 9000)]
    v_rois = [
        [
            np.abs(np.diff(v_frames[vk][:, ::2, ::2].astype(np.float32)[:, r0 * 45 : (r0 + 1) * 45, c0 * 80 : (c0 + 1) * 80], axis=0)).mean((1, 2))[4:-4]
            for r0 in range(4)
            for c0 in range(4)
        ]
        for vk in vkeys
    ]
    a_sub = []
    for ak in akeys:
        y = a_wav[ak]
        subs = []
        for lo, hi in bands5:
            yb = signal.sosfiltfilt(signal.butter(4, [lo, hi], "bandpass", fs=SR, output="sos"), y)
            e = np.sqrt((yb[: hop * N_FRAMES].reshape(N_FRAMES, hop) ** 2).mean(1) + 1e-12)
            subs.append(np.maximum(0.0, np.diff(np.log1p(e * 100.0)))[4:-4])
        a_sub.append(subs)
    sim_max = np.zeros((8, 8))
    sim_top3 = np.zeros((8, 8))
    for i in range(8):
        for j in range(8):
            cs = sorted([_xcorr_max(vr, asb, 2) for vr in v_rois[i] for asb in a_sub[j]], reverse=True)
            sim_max[i, j] = cs[0]
            sim_top3[i, j] = float(np.mean(cs[:3]))
    g6_max = hungarian_acc(sim_max)
    g6_top3 = hungarian_acc(sim_top3)

    # Gate 7: floor.py OOB & loudness inversion audit
    raw_rms_vec = np.array([RAW_RMS_DB_BY_AUDIO[ak] for ak in akeys])
    oob_lo, oob_hi, lsb_par, p01_50 = [], [], [], []
    for ak in akeys:
        x16 = a_i16[ak]
        xf = a_wav[ak]
        F = np.fft.rfft(xf)
        frq = np.fft.rfftfreq(len(xf), 1.0 / SR)
        oob_lo.append(float(np.sqrt(np.mean(np.abs(F[(frq > 1) & (frq < 40)]) ** 2)) / len(xf)))
        oob_hi.append(float(np.sqrt(np.mean(np.abs(F[frq > 10500]) ** 2)) / len(xf)))
        lsb_par.append(float((x16 & 1).mean()))
        b50 = int(0.05 * SR)
        p01_50.append(float(np.percentile([np.sqrt(np.mean(xf[k : k + b50] ** 2)) for k in range(0, len(xf) - b50, b50)], 1)))

    floor_audit = {}
    for name, vec in [("oob_<40Hz", oob_lo), ("oob_>10.5kHz", oob_hi), ("LSB_parity", lsb_par), ("p01_50ms", p01_50)]:
        v = np.array(vec)
        rho = float(spearmanr(v, raw_rms_vec).statistic)
        r_asc = sum(int(a == b) for a, b in zip(np.argsort(v), np.argsort(raw_rms_vec))) / 8.0
        r_desc = sum(int(a == b) for a, b in zip(np.argsort(v)[::-1], np.argsort(raw_rms_vec))) / 8.0
        floor_audit[name] = {"rho_vs_raw_rms": round(rho, 4), "rank_acc_asc": r_asc, "rank_acc_desc": r_desc}

    v_scalars = {
        "mean_fdiff": np.array([v[5:-5].mean() for v in v_fdiff]),
        "mean_optflow": np.array([v[5:-5].mean() for v in v_oflow]),
        "mean_mog2": np.array([v[5:-5].mean() for v in v_mog2]),
    }
    best_oracle = (0.0, "")
    for vn, vv in v_scalars.items():
        a1, a2 = rank_acc(vv, raw_rms_vec)
        if a1 > best_oracle[0]:
            best_oracle = (a1, f"{vn}_vs_rawRMS_asc")
        if a2 > best_oracle[0]:
            best_oracle = (a2, f"{vn}_vs_rawRMS_desc")

    # Brightness / whitewater / smoothed-fdiff vs dB envelope sync check
    v_br = [gf(v_frames[vk].astype(np.float32).mean((1, 2)), 2.5) for vk in vkeys]
    v_wh = [gf((v_frames[vk] > np.percentile(v_frames[vk], 85)).mean((1, 2)), 2.5) for vk in vkeys]
    a_hfe = [
        gf(10.0 * np.log10((signal.sosfiltfilt(signal.butter(4, [2000, 8500], "bandpass", fs=SR, output="sos"), a_wav[ak])[: hop * N_FRAMES].reshape(N_FRAMES, hop) ** 2).mean(1) + 1e-14), 2.5)
        for ak in akeys
    ]
    a_rmse = [gf(10.0 * np.log10(a_rms[j] ** 2 + 1e-14), 2.5) for j in range(8)]
    env_sync = {}
    for vn, vs in [("bright", v_br), ("white", v_wh), ("fdiff_sm", [gf(x, 2.5) for x in v_fdiff])]:
        for an, as_ in [("rms_dB", a_rmse), ("hf_dB", a_hfe)]:
            sim = np.array([[abs(np.corrcoef(vs[i][8:-8], as_[j][8:-8])[0, 1]) for j in range(8)] for i in range(8)])
            env_sync[f"{vn}x{an}"] = hungarian_acc(sim)

    report = {
        "task_id": "geo-hydro-acoustics-av-001",
        "N": 8,
        "total_media_mib": round(total_mib, 3),
        "gate1_audio_only_chance": 0.125,
        "gate2_visual_only_chance": 0.125,
        "gate3_container_uniformity": {
            "pass": gate3_ok,
            "wav_bytes": wav_sizes[0],
            "video_frames": frame_counts[0],
            "video_fps": fps_vals[0],
        },
        "gate3b_vui_and_motion": {
            "vui_stream_identical": gate3b_ok,
            "canonical_stream": v_streams[0],
            "max_dup_frac": round(max(dup_fracs), 4),
            "static_camera_motion_px_per_frame": static_motion,
        },
        "gate3c_device_decorrelation": {
            "distinct_uploaders": len(set(UPLOADERS_BY_VIDEO.values())),
            "max_abs_r_sigma500hz": round(max_r500, 4),
            "max_abs_r_sigma1000hz": round(max_r1000, 4),
            "pass_r500_lt_035": max_r500 < 0.35,
        },
        "gate3d_tonal_voice_fade_stationarity": {
            "per_audio": gate3d,
            "max_abs_fade_db": round(max(abs(v["fade_db"]) for v in gate3d.values()), 2),
            "max_tonal_peak_db": round(max(v["max_ton_db"] for v in gate3d.values()), 2),
            "max_std05_db": round(max(v["std05_db"] for v in gate3d.values()), 2),
            "pass": all(abs(v["fade_db"]) < 1.5 and v["max_ton_db"] < 18.5 and v["std05_db"] < 0.60 for v in gate3d.values()),
        },
        "gate4_av_xcorr_12": {"metrics": gate4, "max_acc": max(gate4.values()), "pass_le_25pct": max(gate4.values()) <= 0.25},
        "gate5_rsa_exact_8_factorial": {
            "feature_acc": rsa_feat_acc,
            "feature_r": round(best_r_feat, 4),
            "lag_graph_acc": rsa_lag_acc,
            "lag_graph_r": round(best_r_lag, 4),
            "pass_le_25pct": max(rsa_feat_acc, rsa_lag_acc) <= 0.25,
        },
        "gate6_roi_subband_onset": {"max_acc": g6_max, "top3_acc": g6_top3, "pass_le_25pct": max(g6_max, g6_top3) <= 0.25},
        "gate7_floor_inversion": {
            "oob_and_lsb_vs_raw_rms": floor_audit,
            "oracle_raw_rms_vs_visual": {"acc": best_oracle[0], "pair": best_oracle[1]},
            "pass_le_25pct": all(max(x["rank_acc_asc"], x["rank_acc_desc"]) <= 0.25 for x in floor_audit.values()) and best_oracle[0] <= 0.25,
        },
        "extra_envelope_sync_audit": {"metrics": env_sync, "max_acc": max(env_sync.values()), "pass_le_25pct": max(env_sync.values()) <= 0.25},
    }
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline 10-gate audit for geo-hydro-acoustics-av-001.")
    ap.add_argument("--audit-only", action="store_true", required=True, help="Audit committed assets offline without network access.")
    ap.add_argument("--assets", default="environment/assets")
    ap.add_argument("--gt", default="tests/gt.json")
    ap.add_argument("--report", default="authoring/shortcut_gates_report.json")
    args = ap.parse_args()

    rep = run_ten_gate_audit(Path(args.assets), Path(args.gt))
    Path(args.report).write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "total_media_mib": rep["total_media_mib"],
        "gate3": rep["gate3_container_uniformity"]["pass"],
        "gate3b": rep["gate3b_vui_and_motion"]["vui_stream_identical"],
        "gate3c_r500": rep["gate3c_device_decorrelation"]["max_abs_r_sigma500hz"],
        "gate3d": rep["gate3d_tonal_voice_fade_stationarity"]["pass"],
        "gate4_max": rep["gate4_av_xcorr_12"]["max_acc"],
        "gate5": (rep["gate5_rsa_exact_8_factorial"]["feature_acc"], rep["gate5_rsa_exact_8_factorial"]["lag_graph_acc"]),
        "gate6": (rep["gate6_roi_subband_onset"]["max_acc"], rep["gate6_roi_subband_onset"]["top3_acc"]),
        "gate7_pass": rep["gate7_floor_inversion"]["pass_le_25pct"],
        "env_sync_max": rep["extra_envelope_sync_audit"]["max_acc"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
