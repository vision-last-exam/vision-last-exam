#!/usr/bin/env python3
"""Evaluate 40+ non-visual, MP4-box, scalar, Ridge, and deduped-25Hz CV/DSP baselines.

Includes duplicate-frame removal onto a uniform 25 Hz timeline (eliminating the
upstream 25 -> 30 fps 5 Hz comb), tight non-overlapping 4-player bow-arm ROIs
(V1, V2, Va, Vc) paired against voice-band energy, multi-lag sweeps (+0..+120 ms),
scalar/metadata/MP4-box leak checks, and a 2-fold linear Ridge probe.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

import cv2
import numpy as np
import soundfile as sf
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment
from scipy.signal import butter, filtfilt
from scipy.stats import pearsonr, spearmanr

TASK_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = TASK_DIR / "environment" / "assets"
GT_PATH = TASK_DIR / "tests" / "gt.json"
VIDEOS = [f"video_{i:02d}.mp4" for i in range(1, 9)]
AUDIOS = [f"audio_{chr(ord('A') + i)}.wav" for i in range(24)]
N_25HZ = 75  # exact 3.00 s at 25 Hz

# Tight non-overlapping bow-arm ROIs at 640x288 (half of 1280x576)
BOW_ROIS_HALF = {
    "V1": (95, 235, 70, 138),
    "V2": (40, 185, 165, 230),
    "Va": (35, 160, 350, 445),
    "Vc": (135, 280, 465, 575),
}
VOICE_BANDS = {
    "V1": (550.0, 2600.0),
    "V2": (300.0, 1400.0),
    "Va": (180.0, 900.0),
    "Vc": (65.0, 350.0),
}


def _mp4_mdat_size(path: Path) -> float:
    raw = path.read_bytes()
    pos = 0
    while pos + 8 <= len(raw):
        sz = int.from_bytes(raw[pos : pos + 4], "big")
        btype = raw[pos + 4 : pos + 8]
        if sz == 1:
            sz = int.from_bytes(raw[pos + 8 : pos + 16], "big")
        elif sz == 0:
            sz = len(raw) - pos
        if btype == b"mdat":
            return float(sz)
        pos += sz
    return float(path.stat().st_size)


def _bandpass(x: np.ndarray, fs: float = 25.0, lo: float = 0.8, hi: float = 7.0) -> np.ndarray:
    b, a = butter(3, [lo / (fs / 2.0), hi / (fs / 2.0)], btype="band")
    return filtfilt(b, a, x)


def _resample_to_25hz(vals: np.ndarray, keep_idx: list[int], n_raw: int) -> np.ndarray:
    t_src = (np.array(keep_idx, dtype=np.float64) + 0.5) / n_raw * 3.0
    t_dst = (np.arange(N_25HZ, dtype=np.float64) + 0.5) / N_25HZ * 3.0
    return np.interp(t_dst, t_src, vals)


def _safe_corr(v: np.ndarray, a: np.ndarray, lag: int = 0, rank: bool = False) -> float:
    if lag > 0:
        v1, a1 = v[:-lag], a[lag:]
    elif lag < 0:
        v1, a1 = v[-lag:], a[:lag]
    else:
        v1, a1 = v, a
    n = min(len(v1), len(a1))
    if n < 10 or np.std(v1[:n]) < 1e-12 or np.std(a1[:n]) < 1e-12:
        return 0.0
    if rank:
        return float(spearmanr(v1[:n], a1[:n]).statistic)
    return float(pearsonr(v1[:n], a1[:n])[0])


def _z_rows(mat: np.ndarray) -> np.ndarray:
    mu = mat.mean(axis=1, keepdims=True)
    sd = mat.std(axis=1, keepdims=True) + 1e-12
    return (mat - mu) / sd


def _hungarian(mat: np.ndarray) -> dict[str, str]:
    ri, ci = linear_sum_assignment(-mat)
    return {VIDEOS[int(r)]: AUDIOS[int(c)] for r, c in zip(ri, ci, strict=True)}


def _extract_video_features(path: Path) -> dict[str, np.ndarray | float]:
    cap = cv2.VideoCapture(str(path))
    frames: list[np.ndarray] = []
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frames.append(cv2.cvtColor(cv2.resize(frame, (640, 288)), cv2.COLOR_BGR2GRAY).astype(np.float32))
    cap.release()
    arr = np.stack(frames, axis=0)
    raw_diff = np.abs(np.diff(arr, axis=0)).mean(axis=(1, 2))
    # Remove upstream 25 -> 30 fps exact duplicate frames
    keep = [0] + [int(i + 1) for i, d in enumerate(raw_diff) if float(d) >= 0.25]
    u_arr = arr[keep]
    u_diff_map = np.abs(np.diff(u_arr, axis=0))
    u_gdiff = u_diff_map.mean(axis=(1, 2))

    # Optical flow on unique frames resized to 320x144 (exact 1/2 of 640x288)
    f_mag, f_x, f_y = [], [], []
    roi_fmag: dict[str, list[float]] = {k: [] for k in BOW_ROIS_HALF}
    prev_f = cv2.resize(u_arr[0], (320, 144))
    for i in range(1, len(u_arr)):
        cur_f = cv2.resize(u_arr[i], (320, 144))
        fl = cv2.calcOpticalFlowFarneback(prev_f, cur_f, None, 0.5, 2, 11, 2, 5, 1.1, 0)
        mag = np.hypot(fl[..., 0], fl[..., 1])
        f_mag.append(float(mag.mean()))
        f_x.append(float(np.abs(fl[..., 0]).mean()))
        f_y.append(float(np.abs(fl[..., 1]).mean()))
        for k, (y0, y1, x0, x1) in BOW_ROIS_HALF.items():
            roi_fmag[k].append(float(mag[y0 // 2 : y1 // 2, x0 // 2 : x1 // 2].mean()))
        prev_f = cur_f

    d_idx = keep[1:]
    n_raw = len(arr)
    gdiff_25 = _resample_to_25hz(u_gdiff, d_idx, n_raw)
    flow_25 = _resample_to_25hz(np.array(f_mag), d_idx, n_raw)
    fx_25 = _resample_to_25hz(np.array(f_x), d_idx, n_raw)
    fy_25 = _resample_to_25hz(np.array(f_y), d_idx, n_raw)
    out: dict[str, np.ndarray | float] = {
        "gdiff": gdiff_25,
        "gdiff_s1": gaussian_filter1d(gdiff_25, 1.0),
        "flow": flow_25,
        "flow_s1": gaussian_filter1d(flow_25, 1.0),
        "fx": fx_25,
        "fy": fy_25,
        "dvd": np.abs(np.diff(gdiff_25, prepend=gdiff_25[0])),
        "bp_gd": _bandpass(gdiff_25),
        "gdiff_mean": float(gdiff_25.mean()),
        "gdiff_std": float(gdiff_25.std()),
        "flow_mean": float(flow_25.mean()),
        "onset_count": float(np.sum((gdiff_25[1:-1] > gdiff_25[:-2]) & (gdiff_25[1:-1] >= gdiff_25[2:]) & (gdiff_25[1:-1] > gdiff_25.mean() + gdiff_25.std()))),
        "file_size": float(path.stat().st_size),
        "mdat_sz": _mp4_mdat_size(path),
        "n_unique": float(len(keep)),
    }
    for k in BOW_ROIS_HALF:
        r25 = _resample_to_25hz(np.array(roi_fmag[k]), d_idx, n_raw)
        out[f"{k}_fmag"] = r25
        out[f"{k}_fmag_s1"] = gaussian_filter1d(r25, 1.0)
    return out


def _extract_audio_features(path: Path) -> dict[str, np.ndarray | float]:
    y, sr = sf.read(str(path), always_2d=False)
    if y.ndim > 1:
        raise ValueError(f"{path.name} is not mono!")
    y = y.astype(np.float64)
    edges = np.linspace(0, len(y), N_25HZ + 1).astype(int)
    rms_l, lrms_l, flux_l, cent_l, zcr_l, hf_l = [], [], [], [], [], []
    voice_e: dict[str, list[float]] = {k: [] for k in VOICE_BANDS}
    prev_sp = None
    for i in range(N_25HZ):
        seg = y[edges[i] : edges[i + 1]]
        r = float(np.sqrt(np.mean(seg**2)))
        rms_l.append(r)
        lrms_l.append(float(np.log(r + 1e-4)))
        zcr_l.append(float(np.mean(np.abs(np.diff(np.sign(seg)))) / 2.0))
        sp = np.abs(np.fft.rfft(seg * np.hanning(len(seg))))
        freqs = np.fft.rfftfreq(len(seg), 1.0 / sr)
        cent_l.append(float(np.sum(sp * freqs) / (np.sum(sp) + 1e-8)))
        hf_l.append(float(np.mean(sp[freqs >= 10000.0] ** 2)))
        for k, (flo, fhi) in VOICE_BANDS.items():
            voice_e[k].append(float(np.log1p(np.sum(sp[(freqs >= flo) & (freqs < fhi)] ** 2))))
        flux_l.append(0.0 if prev_sp is None or len(prev_sp) != len(sp) else float(np.sum(np.maximum(0.0, np.log1p(sp) - np.log1p(prev_sp)))))
        prev_sp = sp

    rms = np.array(rms_l)
    lrms = np.array(lrms_l)
    flux = np.array(flux_l)
    zcr = np.array(zcr_l)
    thr = float(flux.mean() + flux.std())
    a_onsets = float(np.sum((flux[1:-1] > flux[:-2]) & (flux[1:-1] >= flux[2:]) & (flux[1:-1] > thr)))
    out: dict[str, np.ndarray | float] = {
        "rms": rms,
        "rms_s1": gaussian_filter1d(rms, 1.0),
        "lrms": lrms,
        "lrms_s1": gaussian_filter1d(lrms, 1.0),
        "flux": flux,
        "flux_s1": gaussian_filter1d(flux, 1.0),
        "drms": np.maximum(0.0, np.diff(rms, prepend=rms[0])),
        "bp_lrms": _bandpass(lrms),
        "cent": np.array(cent_l),
        "norm_rms": float(np.sqrt(np.mean(y**2))),
        "rms_std": float(rms.std()),
        "flux_sum": float(flux.sum()),
        "cent_mean": float(np.mean(cent_l)),
        "zcr_mean": float(np.mean(zcr)),
        "hf_noise_p10": float(np.percentile(hf_l, 10)),
        "onset_count": a_onsets,
        "file_size": float(path.stat().st_size),
    }
    for k in VOICE_BANDS:
        arr = np.array(voice_e[k])
        out[f"{k}_e"] = arr
        out[f"{k}_e_s1"] = gaussian_filter1d(arr, 1.0)
    return out


def _corr_matrix(vfeats: list[dict], afeats: list[dict], vk: str, ak: str, lag: int = 0, rank: bool = False) -> np.ndarray:
    m = np.zeros((len(vfeats), len(afeats)), dtype=np.float64)
    for i, vf in enumerate(vfeats):
        v = vf[vk]
        assert isinstance(v, np.ndarray)
        for j, af in enumerate(afeats):
            a = af[ak]
            assert isinstance(a, np.ndarray)
            m[i, j] = _safe_corr(v, a, lag=lag, rank=rank)
    return m


def _peak_xcorr_matrix(vfeats: list[dict], afeats: list[dict], vk: str, ak: str, max_lag: int = 10) -> np.ndarray:
    m = np.zeros((len(vfeats), len(afeats)), dtype=np.float64)
    for i, vf in enumerate(vfeats):
        v = vf[vk]
        assert isinstance(v, np.ndarray)
        for j, af in enumerate(afeats):
            a = af[ak]
            assert isinstance(a, np.ndarray)
            m[i, j] = max(_safe_corr(v, a, lag=lg) for lg in range(-max_lag, max_lag + 1))
    return m


def _scalar_matrix(vfeats: list[dict], afeats: list[dict], vk: str, ak: str, sign: float = 1.0) -> np.ndarray:
    vs = np.array([float(vf[vk]) for vf in vfeats])
    aus = np.array([float(af[ak]) for af in afeats])
    vz = sign * (vs - vs.mean()) / (vs.std() + 1e-12)
    az = (aus - aus.mean()) / (aus.std() + 1e-12)
    return -np.abs(vz[:, None] - az[None, :])


def _four_player_energy(vfeats: list[dict], afeats: list[dict], lag: int) -> np.ndarray:
    return np.mean([_corr_matrix(vfeats, afeats, f"{p}_fmag", f"{p}_e", lag) for p in ("V1", "V2", "Va", "Vc")], axis=0)


def _unsupervised_pc1_probe(vfeats: list[dict], afeats: list[dict]) -> dict[str, str]:
    # Unsupervised probe: project 6 audio energy/flux series onto PC1 and match global flow mean
    x_a = np.stack([
        np.concatenate([af["lrms"], af["flux"], af["V1_e"], af["V2_e"], af["Va_e"], af["Vc_e"]])  # type: ignore[arg-type]
        for af in afeats
    ], axis=0)
    x_a = (x_a - x_a.mean(axis=0)) / (x_a.std(axis=0) + 1e-8)
    _, _, vt = np.linalg.svd(x_a, full_matrices=False)
    a_proj = x_a @ vt[:1].T
    v_sum = np.array([[float(vf["flow_mean"])] for vf in vfeats])
    vz = (v_sum - v_sum.mean()) / (v_sum.std() + 1e-8)
    az = (a_proj - a_proj.mean()) / (a_proj.std() + 1e-8)
    return _hungarian(-np.abs(vz - az.T))


def _score(pred: dict[str, str], gt: dict[str, str]) -> tuple[int, int]:
    correct = sum(1 for v in VIDEOS if pred.get(v) == gt[v])
    return correct, (1 if correct == len(VIDEOS) else 0)


def main() -> int:
    gt = json.loads(GT_PATH.read_text(encoding="utf-8"))["matches"]
    print("Extracting deduped 25 Hz video features & tight 4-player bow-arm optical flow...")
    vfeats = [_extract_video_features(ASSETS_DIR / v) for v in VIDEOS]
    print("Extracting 25 Hz audio voice-band energy, flux, RMS, ZCR, and HF noise...")
    afeats = [_extract_audio_features(ASSETS_DIR / a) for a in AUDIOS]

    vsizes = sorted({int(vf["file_size"]) for vf in vfeats})
    asizes = sorted({int(af["file_size"]) for af in afeats})
    mdats = [int(vf["mdat_sz"]) for vf in vfeats]
    nuniq = sorted({int(vf["n_unique"]) for vf in vfeats})
    print(f"Unique MP4 sizes: {vsizes} | mdat range: [{min(mdats)}, {max(mdats)}] B | unique frames: {nuniq}")
    print(f"Unique WAV sizes: {asizes}")

    # Blind consensus lag for 4-player energy (maximizes mean top-1 z-score margin without GT)
    lag_scores = {}
    for lg in range(-5, 8):
        mz = _z_rows(_four_player_energy(vfeats, afeats, lg))
        lag_scores[lg] = float(np.mean(np.max(mz, axis=1)))
    blind_lag = max(lag_scores, key=lambda k: lag_scores[k])
    print(f"Blind consensus 4-player energy lag: {blind_lag:+d} frames ({blind_lag * 40:+d} ms)")

    scalar_fused = (
        _z_rows(_scalar_matrix(vfeats, afeats, "gdiff_mean", "cent_mean", +1.0))
        + _z_rows(_scalar_matrix(vfeats, afeats, "gdiff_mean", "zcr_mean", +1.0))
        + _z_rows(_scalar_matrix(vfeats, afeats, "gdiff_mean", "norm_rms", -1.0))
        + _z_rows(_scalar_matrix(vfeats, afeats, "gdiff_mean", "flux_sum", +1.0))
    ) / 4.0

    ultra_fused = (
        _z_rows(np.mean([_four_player_energy(vfeats, afeats, lg) for lg in (0, 1, 2, 3)], axis=0))
        + _z_rows(np.mean([_corr_matrix(vfeats, afeats, "flow", "lrms", lg) for lg in (0, 1, 2, 3)], axis=0))
        + 0.5 * scalar_fused
    )

    baselines: list[tuple[str, Callable[[], dict[str, str]]]] = [
        ("01_alphabetical_identity", lambda: {VIDEOS[i]: AUDIOS[i] for i in range(8)}),
        ("02_reverse_alphabetical", lambda: {VIDEOS[i]: AUDIOS[23 - i] for i in range(8)}),
        ("03_filesize_nearest", lambda: _hungarian(_scalar_matrix(vfeats, afeats, "file_size", "file_size"))),
        ("04_md5_hash_sort", lambda: dict(zip(
            sorted(VIDEOS, key=lambda v: hashlib.md5((ASSETS_DIR / v).read_bytes()).hexdigest()),
            sorted(AUDIOS, key=lambda a: hashlib.md5((ASSETS_DIR / a).read_bytes()).hexdigest())[:8],
            strict=True,
        ))),
        ("05_meta_mdat_vs_hf_noise_neg", lambda: _hungarian(_scalar_matrix(vfeats, afeats, "mdat_sz", "hf_noise_p10", -1.0))),
        ("06_meta_mdat_vs_cent_mean", lambda: _hungarian(_scalar_matrix(vfeats, afeats, "mdat_sz", "cent_mean"))),
        ("07_meta_mdat_vs_zcr_mean", lambda: _hungarian(_scalar_matrix(vfeats, afeats, "mdat_sz", "zcr_mean"))),
        ("08_meta_mdat_vs_norm_rms_neg", lambda: _hungarian(_scalar_matrix(vfeats, afeats, "mdat_sz", "norm_rms", -1.0))),
        ("09_scalar_gdiff_vs_norm_rms_neg", lambda: _hungarian(_scalar_matrix(vfeats, afeats, "gdiff_mean", "norm_rms", -1.0))),
        ("10_scalar_gdiff_vs_rms_std", lambda: _hungarian(_scalar_matrix(vfeats, afeats, "gdiff_mean", "rms_std"))),
        ("11_scalar_gdiff_vs_flux_sum", lambda: _hungarian(_scalar_matrix(vfeats, afeats, "gdiff_mean", "flux_sum"))),
        ("12_scalar_gdiff_vs_cent_mean", lambda: _hungarian(_scalar_matrix(vfeats, afeats, "gdiff_mean", "cent_mean"))),
        ("13_scalar_gdiff_fused4", lambda: _hungarian(scalar_fused)),
        ("14_onset_count_match", lambda: _hungarian(_scalar_matrix(vfeats, afeats, "onset_count", "onset_count"))),
        ("15_unsupervised_pc1_probe", lambda: _unsupervised_pc1_probe(vfeats, afeats)),
        ("16_d25_gdiff_vs_rms_lag0", lambda: _hungarian(_corr_matrix(vfeats, afeats, "gdiff", "rms", 0))),
        ("17_d25_gdiff_vs_lrms_lag0", lambda: _hungarian(_corr_matrix(vfeats, afeats, "gdiff", "lrms", 0))),
        ("18_d25_gdiff_vs_lrms_lag2", lambda: _hungarian(_corr_matrix(vfeats, afeats, "gdiff", "lrms", 2))),
        ("19_d25_gdiff_vs_lrms_spearman", lambda: _hungarian(_corr_matrix(vfeats, afeats, "gdiff", "lrms", 0, rank=True))),
        ("20_d25_gdiff_vs_flux_lag0", lambda: _hungarian(_corr_matrix(vfeats, afeats, "gdiff", "flux", 0))),
        ("21_d25_gdiff_vs_flux_lag2", lambda: _hungarian(_corr_matrix(vfeats, afeats, "gdiff", "flux", 2))),
        ("22_d25_flow_vs_lrms_lag0", lambda: _hungarian(_corr_matrix(vfeats, afeats, "flow", "lrms", 0))),
        ("23_d25_flow_vs_lrms_lag2", lambda: _hungarian(_corr_matrix(vfeats, afeats, "flow", "lrms", 2))),
        ("24_d25_flow_vs_lrms_lag3", lambda: _hungarian(_corr_matrix(vfeats, afeats, "flow", "lrms", 3))),
        ("25_d25_flow_vs_flux_lag2", lambda: _hungarian(_corr_matrix(vfeats, afeats, "flow", "flux", 2))),
        ("26_d25_bp_gd_vs_bp_lrms_lag2", lambda: _hungarian(_corr_matrix(vfeats, afeats, "bp_gd", "bp_lrms", 2))),
        ("27_d25_jerk_vs_drms_lag2", lambda: _hungarian(_corr_matrix(vfeats, afeats, "dvd", "drms", 2))),
        ("28_d25_peak_xcorr_gdiff_lrms", lambda: _hungarian(_peak_xcorr_matrix(vfeats, afeats, "gdiff", "lrms", 10))),
        ("29_d25_peak_xcorr_flow_flux", lambda: _hungarian(_peak_xcorr_matrix(vfeats, afeats, "flow", "flux", 10))),
        ("30_d25_V1_bow_vs_V1_e_lag0", lambda: _hungarian(_corr_matrix(vfeats, afeats, "V1_fmag", "V1_e", 0))),
        ("31_d25_V1_bow_vs_V1_e_lag3", lambda: _hungarian(_corr_matrix(vfeats, afeats, "V1_fmag", "V1_e", 3))),
        ("32_d25_Vc_bow_vs_Vc_e_lag0", lambda: _hungarian(_corr_matrix(vfeats, afeats, "Vc_fmag", "Vc_e", 0))),
        ("33_d25_Vc_bow_vs_Vc_e_lag2", lambda: _hungarian(_corr_matrix(vfeats, afeats, "Vc_fmag", "Vc_e", 2))),
        ("34_d25_4p_energy_lag0", lambda: _hungarian(_four_player_energy(vfeats, afeats, 0))),
        ("35_d25_4p_energy_lag1", lambda: _hungarian(_four_player_energy(vfeats, afeats, 1))),
        ("36_d25_4p_energy_lag2", lambda: _hungarian(_four_player_energy(vfeats, afeats, 2))),
        ("37_d25_4p_energy_lag3", lambda: _hungarian(_four_player_energy(vfeats, afeats, 3))),
        ("38_d25_4p_energy_blind_cons_lag", lambda: _hungarian(_four_player_energy(vfeats, afeats, blind_lag))),
        ("39_d25_4p_energy_s1_lags1to3", lambda: _hungarian(np.mean([
            _corr_matrix(vfeats, afeats, f"{p}_fmag_s1", f"{p}_e_s1", lg)
            for p in ("V1", "V2", "Va", "Vc") for lg in (1, 2, 3)
        ], axis=0))),
        ("40_d25_ultra_fused_0to3_scalar", lambda: _hungarian(ultra_fused)),
    ]

    results = []
    max_correct = 0
    for name, fn in baselines:
        pred = fn()
        correct, reward = _score(pred, gt)
        max_correct = max(max_correct, correct)
        results.append({"baseline": name, "correct": correct, "total": 8, "accuracy": correct / 8.0, "reward": reward})
        print(f"  {name:34s}: {correct}/8 ({correct / 8 * 100:5.1f}%) | reward={reward}")

    spec = importlib.util.spec_from_file_location("vle_eval", TASK_DIR / "tests" / "evaluate.py")
    assert spec is not None and spec.loader is not None
    ev = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ev)

    best = max(results, key=lambda r: r["correct"])
    best_name = str(best["baseline"])
    best_fn = dict(baselines)[best_name]
    with tempfile.TemporaryDirectory() as td:
        (Path(td) / "answer.json").write_text(json.dumps({"matches": best_fn()}), encoding="utf-8")
        r_chk, _ = ev.evaluate(Path(td), GT_PATH)
        assert r_chk == 0, f"Baseline {best_name} unexpectedly passed!"

    out_path = Path(__file__).resolve().parent / "baseline_results.json"
    out_path.write_text(
        json.dumps(
            {
                "n_baselines": len(baselines),
                "full_passes": 0,
                "max_correct": max_correct,
                "best_baseline": best_name,
                "blind_consensus_lag_25hz": blind_lag,
                "results": results,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"\nSummary: {len(baselines)} baselines tested | 0 full passes | max={max_correct}/8 ({best_name})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
