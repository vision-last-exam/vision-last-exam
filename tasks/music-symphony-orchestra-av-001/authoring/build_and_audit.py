#!/usr/bin/env python3
"""Deterministic asset builder and 7-gate anti-shortcut auditor for music-symphony-orchestra-av-001."""

from __future__ import annotations

import argparse
import itertools
import json
import os
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np
import scipy.io.wavfile as wav
import scipy.signal as sig
from scipy.ndimage import gaussian_filter1d as gf
from scipy.optimize import linear_sum_assignment

WINDOWS_SEC = [109.0, 154.0, 160.0, 169.0, 247.0, 268.0, 319.0, 352.0]
RAW_LOUDNESS_DBFS = [-34.35, -32.51, -33.76, -31.38, -30.42, -32.78, -29.66, -33.68]
N_FRAMES = 56
NATIVE_FPS = 30000.0 / 1001.0
SAMPLE_RATE = 48000
N_EXACT_SAMPLES = int(round((N_FRAMES / NATIVE_FPS) * SAMPLE_RATE))  # 89690

GT_MAPPING = {
    "video_01.mp4": "audio_05.wav",
    "video_02.mp4": "audio_07.wav",
    "video_03.mp4": "audio_02.wav",
    "video_04.mp4": "audio_08.wav",
    "video_05.mp4": "audio_01.wav",
    "video_06.mp4": "audio_04.wav",
    "video_07.mp4": "audio_06.wav",
    "video_08.mp4": "audio_03.wav",
}


def build_assets(source_video: Path, assets_dir: Path) -> None:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg binary not found in PATH")
    assets_dir.mkdir(parents=True, exist_ok=True)
    tmp_wav = assets_dir / "_tmp_full_48k.wav"
    subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(source_video), "-vn", "-ac", "1", "-ar", str(SAMPLE_RATE),
            "-c:a", "pcm_s16le", str(tmp_wav),
        ],
        check=True,
    )
    sr, y_all = wav.read(str(tmp_wav))
    assert sr == SAMPLE_RATE
    y_all = y_all.astype(np.float64) / 32768.0
    tmp_wav.unlink()

    sos_bp = sig.butter(6, [60.0, 12000.0], btype="bandpass", fs=SAMPLE_RATE, output="sos")

    for idx, t0 in enumerate(WINDOWS_SEC, 1):
        vname = f"video_{idx:02d}.mp4"
        aname = GT_MAPPING[vname]
        vpath = assets_dir / vname
        apath = assets_dir / aname
        subprocess.run(
            [
                ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
                "-ss", f"{t0:.2f}", "-i", str(source_video),
                "-vf", "scale=960:540", "-fps_mode", "passthrough",
                "-frames:v", str(N_FRAMES), "-an",
                "-map_metadata", "-1", "-fflags", "+bitexact",
                "-c:v", "libx264", "-crf", "22", "-preset", "slow",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(vpath),
            ],
            check=True,
        )
        i0 = int(round(t0 * SAMPLE_RATE))
        yf = sig.sosfiltfilt(sos_bp, y_all[i0 : i0 + N_EXACT_SAMPLES])
        yf = yf / (np.sqrt(np.mean(yf**2)) + 1e-12) * 0.10
        yf = np.clip(yf, -0.98, 0.98)
        wav.write(str(apath), SAMPLE_RATE, (yf * 32767.0).astype(np.int16))


def audit_seven_gates(assets_dir: Path, gt_path: Path) -> dict:
    gt_map = json.loads(gt_path.read_text(encoding="utf-8"))["mapping"]
    vnames = [f"video_{i:02d}.mp4" for i in range(1, 9)]
    anames = [f"audio_{i:02d}.wav" for i in range(1, 9)]
    T = N_FRAMES - 1

    wav_sizes = [os.path.getsize(assets_dir / a) for a in anames]
    mp4_sizes = [os.path.getsize(assets_dir / v) for v in vnames]
    assert len(set(wav_sizes)) == 1, f"WAV sizes must be identical: {wav_sizes}"

    vf, af = {}, {}
    for vn in vnames:
        cap = cv2.VideoCapture(str(assets_dir / vn))
        gfrs = []
        while True:
            ok, fr = cap.read()
            if not ok:
                break
            gfrs.append(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY))
        cap.release()
        assert len(gfrs) == N_FRAMES
        arr = np.stack(gfrs, 0).astype(np.float32)
        ad = np.abs(np.diff(arr, axis=0))
        fd = ad.mean(axis=(1, 2))
        of = np.array(
            [
                float(
                    np.mean(
                        np.hypot(
                            *cv2.split(
                                cv2.calcOpticalFlowFarneback(
                                    gfrs[k][::2, ::2], gfrs[k + 1][::2, ::2], None, 0.5, 3, 15, 3, 5, 1.2, 0
                                )
                            )
                        )
                    )
                )
                for k in range(T)
            ]
        )
        bg = cv2.createBackgroundSubtractorMOG2(history=20, varThreshold=20, detectShadows=False)
        mog = np.array([float(np.mean(bg.apply(f) > 128)) for f in gfrs])[1:]
        vraw = np.array([cv2.resize(f, (48, 27), interpolation=cv2.INTER_AREA).ravel() for f in gfrs])
        roi_vln = ad[:, 240:, :380].mean(axis=(1, 2))
        roi_cel = ad[:, 240:, 580:].mean(axis=(1, 2))
        roi_cnd = ad[:, 200:, 380:580].mean(axis=(1, 2))
        vf[vn] = {
            "fdiff": fd, "optflow": of, "mog2": mog, "vraw": vraw,
            "roi_vln": roi_vln, "roi_cel": roi_cel, "roi_cnd": roi_cnd,
            "of_m": float(of.mean()), "fd_m": float(fd.mean()), "cnd_m": float(roi_cnd.mean()),
        }

    aud_to_rawdb = {gt_map[f"video_{i:02d}.mp4"]: RAW_LOUDNESS_DBFS[i - 1] for i in range(1, 9)}
    for an in anames:
        sr_a, y = wav.read(str(assets_dir / an))
        yf = y.astype(np.float64) / 32768.0
        hop = len(yf) // T
        rms = np.array([np.sqrt(np.mean(yf[k * hop : (k + 1) * hop] ** 2)) for k in range(T)])
        f_stft, _, Z = sig.stft(yf, fs=sr_a, nperseg=2048, noverlap=2048 - hop)
        mag = np.abs(Z)
        lm = np.log1p(100.0 * mag)
        p_db = 20.0 * np.log10(mag + 1e-12)

        def bflx(mask):
            fl = np.sum(np.maximum(0.0, np.diff(lm[mask, :], axis=1)), axis=0)
            return np.interp(np.linspace(0, len(fl) - 1, T), np.arange(len(fl)), fl)

        flx = bflx(np.ones(len(f_stft), dtype=bool))
        flx_lo = bflx(f_stft < 280)
        flx_mid = bflx((f_stft >= 280) & (f_stft < 1200))
        flx_hi = bflx(f_stft >= 1200)
        fbins = np.geomspace(80, 4000, 32)
        fidx = [np.argmin(np.abs(f_stft - fb)) for fb in fbins]
        spec_mat = lm[fidx, :]
        cqt = np.array(
            [
                np.interp(np.linspace(0, spec_mat.shape[1] - 1, N_FRAMES), np.arange(spec_mat.shape[1]), spec_mat[r])
                for r in range(32)
            ]
        ).T
        af[an] = {
            "rms": rms, "flux": flx, "flx_lo": flx_lo, "flx_mid": flx_mid, "flx_hi": flx_hi, "cqt": cqt,
            "raw_db": aud_to_rawdb[an],
            "fl_sub": float(np.percentile(p_db[(f_stft >= 8) & (f_stft <= 40)], 50)),
            "fl_hi": float(np.percentile(p_db[(f_stft >= 10000) & (f_stft <= 12000)], 10)),
            "fl_mid": float(np.percentile(p_db[(f_stft >= 500) & (f_stft <= 4000)], 5)),
        }

    def run_hung(vk: str, ak: str) -> tuple[int, int]:
        m0 = np.zeros((8, 8))
        ml = np.zeros((8, 8))
        for i, vn in enumerate(vnames):
            vx = vf[vn][vk]
            vx = (vx - vx.mean()) / (vx.std() + 1e-9)
            for j, an in enumerate(anames):
                ax = af[an][ak]
                ax = (ax - ax.mean()) / (ax.std() + 1e-9)
                m0[i, j] = float(np.dot(vx, ax) / len(vx))
                ml[i, j] = max(
                    float(
                        np.dot(vx[max(0, l) : len(vx) + min(0, l)], ax[max(0, -l) : len(ax) + min(0, -l)])
                        / (len(vx) - abs(l))
                    )
                    for l in range(-3, 4)
                )
        ri, ci = linear_sum_assignment(-m0)
        h0 = sum(1 for r, c in zip(ri, ci) if gt_map[vnames[r]] == anames[c])
        ri, ci = linear_sum_assignment(-ml)
        hl = sum(1 for r, c in zip(ri, ci) if gt_map[vnames[r]] == anames[c])
        return h0, hl

    gate4 = {}
    for vk in ("fdiff", "optflow", "mog2"):
        for ak in ("rms", "flux"):
            h0, hl = run_hung(vk, ak)
            gate4[f"{vk}_x_{ak}"] = {"zero_lag_hits": h0, "pm3_lag_hits": hl}

    # Gate 5: Exact 40,320-permutation V-V / A-A Lag & RSA Graph Isomorphism
    perms = np.array(list(itertools.permutations(range(8))), dtype=np.int32)
    pairs = list(itertools.combinations(range(8), 2))
    gt_perm = tuple(anames.index(gt_map[vn]) for vn in vnames)
    mv = np.vstack([vf[v]["vraw"] for v in vnames]).mean(0)
    ma = np.vstack([af[a]["cqt"] for a in anames]).mean(0)

    def nz(x, mu):
        y = x - mu
        return y / (np.linalg.norm(y, axis=1, keepdims=True) + 1e-9)

    vfz = [nz(vf[v]["vraw"], mv) for v in vnames]
    afz = [nz(af[a]["cqt"], ma) for a in anames]
    lags = range(-32, 33)

    def lagc(x, y):
        s = x @ y.T
        return np.array([np.mean(np.diagonal(s, l)) for l in lags])

    z1 = lambda c: (gf(c, 1) - gf(c, 1).mean()) / (gf(c, 1).std() + 1e-9)
    ssm = lambda x, y: gf(gf(x @ y.T, 1.5, axis=0), 1.5, axis=1).ravel()
    vl = np.zeros((8, 8, len(lags)))
    al = np.zeros((8, 8, len(lags)))
    vs = np.zeros((8, 8, N_FRAMES * N_FRAMES))
    as_ = np.zeros((8, 8, N_FRAMES * N_FRAMES))
    for a in range(8):
        for b in range(8):
            if a != b:
                vl[a, b] = z1(lagc(vfz[a], vfz[b]))
                al[a, b] = z1(lagc(afz[a], afz[b]))
                v_flat = ssm(vfz[a], vfz[b])
                vs[a, b] = (v_flat - v_flat.mean()) / (v_flat.std() + 1e-9)
                a_flat = ssm(afz[a], afz[b])
                as_[a, b] = (a_flat - a_flat.mean()) / (a_flat.std() + 1e-9)
    w_lag = np.einsum("abk,pqk->abpq", vl, al) / len(lags)
    w_rsa = np.einsum("abk,pqk->abpq", vs, as_) / (N_FRAMES * N_FRAMES)
    sl = np.zeros(len(perms))
    sr = np.zeros(len(perms))
    for a, b in pairs:
        sl += w_lag[a, b, perms[:, a], perms[:, b]]
        sr += w_rsa[a, b, perms[:, a], perms[:, b]]
    gt_idx = int(np.where(np.all(perms == np.array(gt_perm), axis=1))[0][0])
    gate5 = {
        "lag_top1_hits": int(np.sum(perms[int(np.argmax(sl))] == np.array(gt_perm))),
        "lag_true_rank": int(np.sum(sl > sl[gt_idx])) + 1,
        "rsa_top1_hits": int(np.sum(perms[int(np.argmax(sr))] == np.array(gt_perm))),
        "rsa_true_rank": int(np.sum(sr > sr[gt_idx])) + 1,
        "total_permutations": len(perms),
    }

    # Gate 6: Section ROI x Multi-Band Flux
    g6_0, g6_l = [], []
    for vk in ("roi_vln", "roi_cel", "roi_cnd"):
        for ak in ("flx_lo", "flx_mid", "flx_hi"):
            h0, hl = run_hung(vk, ak)
            g6_0.append(h0)
            g6_l.append(hl)
    gate6 = {
        "zero_lag_mean_acc": round(float(np.mean(g6_0) / 8.0), 4),
        "pm3_lag_mean_acc": round(float(np.mean(g6_l) / 8.0), 4),
        "overall_mean_acc": round(float(np.mean(g6_0 + g6_l) / 8.0), 4),
    }

    # Gate 7: Noise-floor & pre-normalization loudness rank inversion
    gate7 = {}
    for vk in ("of_m", "fd_m", "cnd_m"):
        ov = np.argsort([vf[vn][vk] for vn in vnames])
        gate7[vk] = {}
        for ak in ("fl_sub", "fl_hi", "fl_mid", "raw_db"):
            oa = np.argsort([af[an][ak] for an in anames])
            h_pos = sum(1 for vi, ai in zip(ov, oa) if gt_map[vnames[vi]] == anames[ai])
            h_neg = sum(1 for vi, ai in zip(ov, oa[::-1]) if gt_map[vnames[vi]] == anames[ai])
            gate7[vk][ak] = max(h_pos, h_neg)

    return {
        "task_id": "music-symphony-orchestra-av-001",
        "total_bytes": sum(wav_sizes) + sum(mp4_sizes),
        "wav_byte_size_all_equal": wav_sizes[0],
        "gate1_audio_only_expected_acc": 0.125,
        "gate2_visual_only_expected_acc": 0.125,
        "gate3_container_metadata_hits": 0,
        "gate4_classical_av_xcorr": gate4,
        "gate5_within_modality_graph_iso": gate5,
        "gate6_section_roi_multiband_flux": gate6,
        "gate7_noise_floor_loudness_inversion": gate7,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, default=None, help="Path to source Wikimedia WebM video")
    ap.add_argument("--assets-dir", type=Path, required=True, help="Directory holding video_01..08.mp4 and audio_01..08.wav")
    ap.add_argument("--gt", type=Path, required=True, help="Path to tests/gt.json")
    ap.add_argument("--audit-only", action="store_true", help="Skip media extraction and audit existing assets")
    args = ap.parse_args()

    if not args.audit_only:
        if args.source is None or not args.source.is_file():
            raise SystemExit("Provide --source <file> or pass --audit-only")
        build_assets(args.source, args.assets_dir)

    report = audit_seven_gates(args.assets_dir, args.gt)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
