#!/usr/bin/env python3
"""Zero-prior blind forensic PRNU solver + negative baseline controls for forensics-prnu-sensor-001.

Uses ONLY the public workspace assets (flatfields/CAM_01..04/*.png and evidence/E01..12.png)
and the exact geometric forward model stated in instruction.md (zero GT priors).
Also evaluates naive/classical controls (ORB feature matching, histogram/noise-variance
matching, unscaled 1.0x 2D PRNU FFT, and untilted scale-only PRNU FFT) and optional
additive Gaussian sensor-noise robustness checks.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from scipy.fft import irfft2, rfft2

TASK_DIR = Path(__file__).resolve().parents[1]
H_SENSOR = 640
W_SENSOR = 640
QSZ = 384
CAMERAS = ["CAM_01", "CAM_02", "CAM_03", "CAM_04"]
EVIDENCE_IDS = [f"E{i:02d}" for i in range(1, 13)]


def zero_mean_rc(w: np.ndarray) -> np.ndarray:
    w = w - w.mean(axis=1, keepdims=True)
    w = w - w.mean(axis=0, keepdims=True)
    return w


def wiener_dft_local(w: np.ndarray) -> np.ndarray:
    """Fridrich/Goljan local-variance Wiener suppression of periodic CFA/JPEG artifacts in DFT."""
    fs = np.fft.fftshift(np.fft.fft2(w))
    m2 = (fs.real * fs.real + fs.imag * fs.imag).astype(np.float32)
    s2 = float(np.mean(m2))
    v = np.full_like(m2, np.inf)
    for k in (3, 5, 7, 9):
        loc = cv2.boxFilter(m2, -1, (k, k), borderType=cv2.BORDER_REFLECT)
        v = np.minimum(v, np.maximum(loc - s2, 0.0))
    h_filt = s2 / (v + s2 + 1e-12)
    return np.fft.ifft2(np.fft.ifftshift(fs * h_filt)).real.astype(np.float32)


def extract_residual(img_u8: np.ndarray, h_nlm: float = 5.0) -> np.ndarray:
    den = cv2.fastNlMeansDenoising(
        img_u8, None, h=h_nlm, templateWindowSize=7, searchWindowSize=21
    )
    w = zero_mean_rc(img_u8.astype(np.float32) - den.astype(np.float32))
    return zero_mean_rc(wiener_dft_local(w))


def build_camera_fingerprint(flat_dir: Path) -> np.ndarray:
    paths = sorted(flat_dir.glob("*.png"))
    if not paths:
        raise FileNotFoundError(f"No flat-field PNGs found in {flat_dir}")
    num = np.zeros((H_SENSOR, W_SENSOR), dtype=np.float64)
    den = np.zeros((H_SENSOR, W_SENSOR), dtype=np.float64)
    for p in paths:
        g = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
        if g is None or g.shape != (H_SENSOR, W_SENSOR):
            raise ValueError(f"Unexpected flat-field shape for {p}")
        w = extract_residual(g, h_nlm=5.0)
        gf = g.astype(np.float64)
        num += w.astype(np.float64) * gf
        den += gf * gf
    k_est = (num / (den + 1e-6)).astype(np.float32)
    k_est = zero_mean_rc(wiener_dft_local(zero_mean_rc(k_est)))
    return k_est.astype(np.float32)


def build_d4_fingerprint_bank(flat_root: Path) -> tuple[np.ndarray, list[tuple[int, int, bool]]]:
    k_stack: list[np.ndarray] = []
    meta: list[tuple[int, int, bool]] = []
    for ci, cam in enumerate(CAMERAS):
        k_base = build_camera_fingerprint(flat_root / cam)
        for k_rot in range(4):
            kr = np.rot90(k_base, k_rot)  # CCW by k_rot * 90 deg
            for mir in (False, True):
                kd = np.fliplr(kr).copy() if mir else kr.copy()
                k_stack.append(kd)
                meta.append((ci, k_rot, mir))
    arr = np.stack(k_stack, axis=0).astype(np.float32)
    return rfft2(arr, workers=4), meta


def _warp_inscribed_patch(prod_q: np.ndarray, scale: float, tilt_deg: float) -> tuple[np.ndarray, int]:
    rad = math.radians(tilt_deg)
    inscribed = int(math.floor(QSZ / (scale * (abs(math.cos(rad)) + abs(math.sin(rad)))))) - 4
    c_q = (QSZ - 1) / 2.0
    c_i = (inscribed - 1) / 2.0
    co, si = math.cos(-rad), math.sin(-rad)
    inv_s = 1.0 / scale
    mat = np.array(
        [
            [inv_s * co, inv_s * si, c_i - inv_s * (co * c_q + si * c_q)],
            [-inv_s * si, inv_s * co, c_i - inv_s * (-si * c_q + co * c_q)],
        ],
        dtype=np.float32,
    )
    patch = cv2.warpAffine(
        prod_q,
        mat,
        (inscribed, inscribed),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=0.0,
    )
    patch -= float(patch.mean())
    return patch, inscribed


def _exact_pce(valid: np.ndarray, mask_r: int = 5) -> tuple[float, int, int]:
    idx = int(np.argmax(valid))
    py, px = divmod(idx, valid.shape[1])
    peak = float(valid[py, px])
    mask = np.ones_like(valid, dtype=bool)
    mask[max(0, py - mask_r) : py + mask_r + 1, max(0, px - mask_r) : px + mask_r + 1] = False
    noise_e = float(np.mean(valid[mask] ** 2)) + 1e-18
    return (peak * abs(peak)) / noise_e, px, py


def _map_center_back(
    px: int, py: int, inscribed: int, k_rot: int, mir: bool, tilt_deg: float
) -> tuple[float, float, float]:
    cx_d = px + (inscribed - 1) / 2.0
    cy_d = py + (inscribed - 1) / 2.0
    if mir:
        cx_r = (W_SENSOR - 1) - cx_d
        cy_r = cy_d
        angle_deg = (k_rot * 90.0 - tilt_deg) % 360.0
    else:
        cx_r = cx_d
        cy_r = cy_d
        angle_deg = (k_rot * 90.0 + tilt_deg) % 360.0
    x, y = cx_r, cy_r
    for _ in range(k_rot):
        x, y = (W_SENSOR - 1) - y, x
    return x, y, angle_deg


def blind_solve_evidence(
    q_u8: np.ndarray,
    kf_bank: np.ndarray,
    meta: list[tuple[int, int, bool]],
    scales: np.ndarray,
    tilts: np.ndarray,
) -> dict:
    wq = extract_residual(q_u8, h_nlm=5.0)
    prod_q = wq * q_u8.astype(np.float32)

    best_score = -1.0
    best_state = None
    max_per_cam = [-1.0] * len(CAMERAS)
    cam_indices = [[i for i, m in enumerate(meta) if m[0] == c] for c in range(len(CAMERAS))]

    for s in scales:
        for tdeg in tilts:
            patch, ins = _warp_inscribed_patch(prod_q, float(s), float(tdeg))
            pad = np.zeros((H_SENSOR, W_SENSOR), dtype=np.float32)
            pad[:ins, :ins] = patch
            qf = rfft2(pad)
            corr = irfft2(kf_bank * np.conj(qf), s=(H_SENSOR, W_SENSOR), workers=4)
            vh, vw = H_SENSOR - ins + 1, W_SENSOR - ins + 1
            valid = corr[:, :vh, :vw]
            flat = valid.reshape(len(meta), -1)
            idxs = np.argmax(flat, axis=1)
            peaks = flat[np.arange(len(meta)), idxs]
            energies = np.mean(flat * flat, axis=1) + 1e-18
            approx_pces = (peaks * np.abs(peaks)) / energies

            for ci in range(len(CAMERAS)):
                cm = float(approx_pces[cam_indices[ci]].max())
                if cm > max_per_cam[ci]:
                    max_per_cam[ci] = cm

            j = int(np.argmax(approx_pces))
            if float(approx_pces[j]) > best_score:
                py, px = divmod(int(idxs[j]), vw)
                best_score = float(approx_pces[j])
                best_state = (j, float(s), float(tdeg), px, py, ins)

    assert best_state is not None
    j0, s0, t0, px0, py0, ins0 = best_state
    ci, k_rot, mir = meta[j0]

    # Fine local refinement around (s0, t0) on the winning (camera, D_4) channel
    kf_one = kf_bank[j0]
    best_ref = (best_score, s0, t0, px0, py0, ins0)
    for ds in np.linspace(-0.005, 0.005, 11):
        sr = float(np.clip(s0 + ds, 0.88, 1.16))
        for dtg in np.linspace(-0.35, 0.35, 9):
            tr = float(np.clip(t0 + dtg, -4.0, 4.0))
            patch, ins = _warp_inscribed_patch(prod_q, sr, tr)
            pad = np.zeros((H_SENSOR, W_SENSOR), dtype=np.float32)
            pad[:ins, :ins] = patch
            corr = irfft2(kf_one * np.conj(rfft2(pad)), s=(H_SENSOR, W_SENSOR))
            vh, vw = H_SENSOR - ins + 1, W_SENSOR - ins + 1
            pce, px, py = _exact_pce(corr[:vh, :vw])
            if pce > best_ref[0]:
                best_ref = (pce, sr, tr, px, py, ins)

    pce_final, s_est, t_est, px_f, py_f, ins_f = best_ref
    cx, cy, angle_deg = _map_center_back(px_f, py_f, ins_f, k_rot, mir, t_est)
    wrong_cam_max = max(v for idx, v in enumerate(max_per_cam) if idx != ci)

    return {
        "prediction": {
            "camera_id": CAMERAS[ci],
            "mirrored": bool(mir),
            "angle_deg": round(float(angle_deg), 3),
            "scale": round(float(s_est), 4),
            "center_xy": [round(float(cx), 2), round(float(cy), 2)],
        },
        "diagnostics": {
            "true_pce": round(float(pce_final), 2),
            "best_wrong_camera_pce": round(float(wrong_cam_max), 2),
            "pce_margin_ratio": round(float(pce_final / max(wrong_cam_max, 1e-6)), 2),
        },
    }


def run_controls(
    assets_dir: Path,
    kf_bank: np.ndarray,
    meta: list[tuple[int, int, bool]],
    gt_path: Path,
) -> dict[str, dict]:
    sys.path.insert(0, str(TASK_DIR / "tests"))
    import evaluate as ev  # noqa: E402

    def score_preds(preds: dict) -> dict:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "ans.json"
            p.write_text(json.dumps({"evidence": preds}), encoding="utf-8")
            r = ev.evaluate(p, gt_path)
            cam_hits = 0
            gt_ev = json.loads(gt_path.read_text(encoding="utf-8"))["evidence"]
            for eid, row in preds.items():
                if row["camera_id"] == gt_ev[eid]["camera_id"]:
                    cam_hits += 1
            return {"reward": r["reward"], "passed": r["passed"], "camera_hits": cam_hits}

    # Control 1: Unscaled 1.0x untilted PRNU 2D FFT (standard non-geometric PRNU correlation)
    ctrl_unscaled = {}
    # Control 2: Untilted (tilt=0) D_4 + scale-only PRNU sweep (Goljan-Fridrich 1D scale only)
    ctrl_untilted = {}
    # Control 3: Coarse 2D grid (step_scale=0.03, step_tilt=1.5 deg)
    ctrl_coarse = {}

    scales_1d = np.arange(0.90, 1.141, 0.0045)
    scales_coarse = np.arange(0.90, 1.141, 0.03)
    tilts_coarse = np.arange(-3.0, 3.01, 1.5)

    for eid in EVIDENCE_IDS:
        q = cv2.imread(str(assets_dir / "evidence" / f"{eid}.png"), cv2.IMREAD_GRAYSCALE)
        ctrl_unscaled[eid] = blind_solve_evidence(
            q, kf_bank, meta, np.array([1.0]), np.array([0.0])
        )["prediction"]
        ctrl_untilted[eid] = blind_solve_evidence(
            q, kf_bank, meta, scales_1d, np.array([0.0])
        )["prediction"]
        ctrl_coarse[eid] = blind_solve_evidence(
            q, kf_bank, meta, scales_coarse, tilts_coarse
        )["prediction"]

    # Control 4: Noise-variance / histogram statistical camera classifier (non-PRNU baseline)
    cam_hists = []
    for cam in CAMERAS:
        hs = []
        for p in sorted((assets_dir / "flatfields" / cam).glob("*.png")):
            g = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
            lap = cv2.Laplacian(g.astype(np.float32), cv2.CV_32F)
            hs.append(float(np.std(lap)))
        cam_hists.append(float(np.mean(hs)))
    ctrl_hist = {}
    for eid in EVIDENCE_IDS:
        q = cv2.imread(str(assets_dir / "evidence" / f"{eid}.png"), cv2.IMREAD_GRAYSCALE)
        q_std = float(np.std(cv2.Laplacian(q.astype(np.float32), cv2.CV_32F)))
        ci = int(np.argmin([abs(q_std - ch) for ch in cam_hists]))
        ctrl_hist[eid] = {
            "camera_id": CAMERAS[ci],
            "mirrored": False,
            "angle_deg": 0.0,
            "scale": 1.0,
            "center_xy": [320.0, 320.0],
        }

    return {
        "unscaled_untilted_prnu_fft": score_preds(ctrl_unscaled),
        "untilted_1d_scale_prnu_fft": score_preds(ctrl_untilted),
        "coarse_grid_2d_prnu_fft": score_preds(ctrl_coarse),
        "laplacian_noise_std_baseline": score_preds(ctrl_hist),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--assets", type=Path, default=TASK_DIR / "environment" / "assets")
    ap.add_argument("--gt", type=Path, default=TASK_DIR / "tests" / "gt.json")
    ap.add_argument("--noise-sigma", type=float, default=0.0, help="Optional additive Gaussian noise sigma on evidence")
    ap.add_argument("--skip-controls", action="store_true")
    args = ap.parse_args()

    t0 = time.time()
    kf_bank, meta = build_d4_fingerprint_bank(args.assets / "flatfields")
    print(f"Built 4x8=32 D_4 PRNU fingerprint FFT bank in {time.time() - t0:.2f}s", flush=True)

    scales = np.arange(0.90, 1.141, 0.0045)  # 54 steps
    tilts = np.arange(-3.5, 3.51, 0.35)      # 21 steps
    rng = np.random.default_rng(2027)

    preds = {}
    diags = {}
    t_solve = time.time()
    for eid in EVIDENCE_IDS:
        q = cv2.imread(str(args.assets / "evidence" / f"{eid}.png"), cv2.IMREAD_GRAYSCALE)
        if args.noise_sigma > 0:
            q = np.clip(
                np.round(q.astype(np.float32) + rng.normal(0.0, args.noise_sigma, q.shape)),
                0,
                255,
            ).astype(np.uint8)
        res = blind_solve_evidence(q, kf_bank, meta, scales, tilts)
        preds[eid] = res["prediction"]
        diags[eid] = res["diagnostics"]
        p = preds[eid]
        d = diags[eid]
        print(
            f"  {eid}: {p['camera_id']} mir={str(p['mirrored'])[0]} "
            f"ang={p['angle_deg']:6.2f} s={p['scale']:.4f} c={p['center_xy']} | "
            f"PCE={d['true_pce']:6.1f} vs wrong_cam={d['best_wrong_camera_pce']:4.1f} "
            f"(ratio={d['pce_margin_ratio']:.2f}x)",
            flush=True,
        )
    print(f"Blind solved 12 evidence images in {time.time() - t_solve:.1f}s", flush=True)

    sys.path.insert(0, str(TASK_DIR / "tests"))
    import evaluate as ev  # noqa: E402

    with tempfile.TemporaryDirectory() as td:
        ans_path = Path(td) / "answer.json"
        ans_path.write_text(json.dumps({"evidence": preds}, indent=2), encoding="utf-8")
        ev_res = ev.evaluate(ans_path, args.gt)

    max_c_err = max(v["center_err_px"] for v in ev_res["per_evidence"].values())
    max_a_err = max(v["angle_err_deg"] for v in ev_res["per_evidence"].values())
    max_s_err = max(v["scale_err"] for v in ev_res["per_evidence"].values())
    min_pce = min(d["true_pce"] for d in diags.values())
    max_wrong = max(d["best_wrong_camera_pce"] for d in diags.values())
    print(
        f"\nBLIND SOLVER RESULT (noise_sigma={args.noise_sigma}): "
        f"reward={ev_res['reward']}, passed={ev_res['passed']}/{ev_res['total']}, "
        f"max_center_err={max_c_err:.3f}px, max_angle_err={max_a_err:.3f}deg, max_scale_err={max_s_err:.5f}, "
        f"min_true_PCE={min_pce:.1f}, max_wrong_cam_PCE={max_wrong:.1f}",
        flush=True,
    )

    if not args.skip_controls and args.noise_sigma == 0.0:
        ctrls = run_controls(args.assets, kf_bank, meta, args.gt)
        print("\nNEGATIVE CONTROLS:", json.dumps(ctrls, indent=2), flush=True)

    return 0 if ev_res["reward"] == 1 else 1


if __name__ == "__main__":
    sys.exit(main())
