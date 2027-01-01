#!/usr/bin/env python3
"""End-to-end verification and classical CV / medical-registration baseline suite for `med-mri-oblique-001`."""
from __future__ import annotations

import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

TASK = pathlib.Path(__file__).resolve().parents[1]
ASSETS = TASK / "environment" / "assets"
TESTS = TASK / "tests"
SOL = TASK / "solution"


def run_verifier(ws: pathlib.Path, logs: pathlib.Path) -> tuple[int, dict]:
    env = os.environ.copy()
    env["VLE_WORKSPACE_DIR"] = str(ws)
    env["VLE_LOG_DIR"] = str(logs)
    env["VLE_PYTHON"] = os.path.abspath(sys.executable)
    subprocess.run(["bash", str(TESTS / "test.sh")], env=env, check=True)
    rw = int((logs / "reward.txt").read_text(encoding="utf-8").strip())
    rep = json.loads((logs / "report.json").read_text(encoding="utf-8"))
    return rw, rep


def load_images() -> tuple[list[str], list[np.ndarray], list[str], list[np.ndarray]]:
    pids = [f"patient_{i:02d}" for i in range(1, 17)]
    sids = [f"scan_{i:02d}" for i in range(1, 17)]
    t1s = [cv2.imread(str(ASSETS / "t1w" / f"{p}.png"), cv2.IMREAD_GRAYSCALE) for p in pids]
    fls = [cv2.imread(str(ASSETS / "flair" / f"{s}.png"), cv2.IMREAD_GRAYSCALE) for s in sids]
    return pids, t1s, sids, fls


def cfog_map(im: np.ndarray, size: int = 64) -> np.ndarray:
    gx = cv2.Sobel(im.astype(np.float32), cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(im.astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(gx, gy)
    ang = np.arctan2(gy, gx) % np.pi
    nb = 9
    ch = np.zeros((nb, size, size), np.float32)
    b = ang / np.pi * nb
    b0 = np.floor(b).astype(np.int32) % nb
    b1 = (b0 + 1) % nb
    w1 = b - np.floor(b)
    for k in range(nb):
        c = np.where(b0 == k, mag * (1.0 - w1), 0.0) + np.where(b1 == k, mag * w1, 0.0)
        ch[k] = cv2.resize(cv2.GaussianBlur(c, (0, 0), 1.8), (size, size), interpolation=cv2.INTER_AREA)
    yy, xx = np.mgrid[:size, :size]
    in_m = (((yy - size / 2) ** 2 + (xx - size / 2) ** 2) <= (size * 0.42) ** 2).astype(np.float32)
    ch *= in_m[None, :, :]
    ch -= ch.mean(axis=(1, 2), keepdims=True)
    return ch / max(float(np.linalg.norm(ch)), 1e-6)


def mind_map(im: np.ndarray, size: int = 64) -> np.ndarray:
    sm = cv2.GaussianBlur(cv2.resize(im.astype(np.float32), (size, size), interpolation=cv2.INTER_AREA), (0, 0), 1.0)
    shifts = [(-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)]
    ds = np.stack([cv2.GaussianBlur((sm - np.roll(np.roll(sm, dy, 0), dx, 1)) ** 2, (0, 0), 1.5) for dy, dx in shifts])
    m = np.exp(-ds / np.maximum(ds.mean(axis=0, keepdims=True), 1e-3))
    yy, xx = np.mgrid[:size, :size]
    in_m = (((yy - size / 2) ** 2 + (xx - size / 2) ** 2) <= (size * 0.42) ** 2).astype(np.float32)
    m *= in_m[None, :, :]
    m -= m.mean(axis=(1, 2), keepdims=True)
    return m / max(float(np.linalg.norm(m)), 1e-6)


def csf_map(im: np.ndarray, size: int = 64) -> np.ndarray:
    h, w = im.shape
    yy, xx = np.mgrid[:h, :w]
    in_m = ((yy - h / 2) ** 2 + (xx - w / 2) ** 2) <= (h * 0.43) ** 2
    thr = np.percentile(im[in_m], 16)
    m = cv2.GaussianBlur(((im <= thr) & in_m).astype(np.float32), (0, 0), 2.2)
    c = cv2.resize(m, (size, size), interpolation=cv2.INTER_AREA)[None, :, :]
    c -= c.mean()
    return c / max(float(np.linalg.norm(c)), 1e-6)


def raw_map(im: np.ndarray, size: int = 64, invert: bool = False) -> np.ndarray:
    f = (255.0 - im.astype(np.float32)) if invert else im.astype(np.float32)
    c = cv2.resize(f, (size, size), interpolation=cv2.INTER_AREA)[None, :, :]
    yy, xx = np.mgrid[:size, :size]
    in_m = (((yy - size / 2) ** 2 + (xx - size / 2) ** 2) <= (size * 0.42) ** 2).astype(np.float32)
    c *= in_m[None, :, :]
    c -= c.mean()
    return c / max(float(np.linalg.norm(c)), 1e-6)


def soft_vent_hp_map(im: np.ndarray, size: int = 64, is_t1: bool = True) -> np.ndarray:
    h, w = im.shape
    cen = (h - 1) / 2.0
    yy, xx = np.mgrid[:h, :w].astype(np.float32) - cen
    rr = np.hypot(xx, yy)
    mask = np.clip((h * 0.45 - rr) / 2.0, 0.0, 1.0)
    f = im.astype(np.float32)
    if is_t1:
        vent = np.clip((68.0 - f) / 49.0, 0.0, 1.0) * mask
    else:
        base = float(np.percentile(f[(rr < h * 0.35) & (rr > h * 0.17)], 36))
        vent = np.clip((base * 0.78 - f) / max(base * 0.54, 1.0), 0.0, 1.0) * mask
    hp = (cv2.GaussianBlur(f, (0, 0), 1.2) - cv2.GaussianBlur(f, (0, 0), 7.0)) * mask
    if not is_t1:
        hp = -hp
    hp = hp / max(float(np.std(hp[mask > 0.5])), 1e-6)
    ch = np.stack([
        cv2.resize(vent - vent.mean(), (size, size), interpolation=cv2.INTER_AREA),
        cv2.resize(hp - hp.mean(), (size, size), interpolation=cv2.INTER_AREA),
    ])
    return ch / max(float(np.linalg.norm(ch)), 1e-6)


def predict_quad_from_t1_stats(im: np.ndarray, mode: str = "least_csf") -> str:
    h, w = im.shape
    yy, xx = np.mgrid[:h, :w]
    circ_in = ((yy - h / 2) ** 2 + (xx - w / 2) ** 2) <= (h * 0.44) ** 2
    qmasks = {
        "top_left": circ_in & (yy < h // 2) & (xx < w // 2),
        "top_right": circ_in & (yy < h // 2) & (xx >= w // 2),
        "bottom_left": circ_in & (yy >= h // 2) & (xx < w // 2),
        "bottom_right": circ_in & (yy >= h // 2) & (xx >= w // 2),
    }
    if mode == "least_csf":
        vals = {q: float((im[m] < 70).mean()) for q, m in qmasks.items()}
        return min(vals, key=vals.get)
    vals = {q: float(im[m].mean()) for q, m in qmasks.items()}
    return max(vals, key=vals.get)


def run_4dof_baseline(
    t1s: list[np.ndarray],
    fls: list[np.ndarray],
    pids: list[str],
    sids: list[str],
    feat_fn,
    scales=(0.90, 0.95, 1.0, 1.05, 1.10),
    t1_feat_fn=None,
) -> dict:
    n = len(t1s)
    h, w = t1s[0].shape
    t1_fn = t1_feat_fn or feat_fn
    t1_fft = np.stack([np.fft.rfft2(t1_fn(im, 64)) for im in t1s])
    S = np.full((n, n), -1e9)
    best_ang = np.zeros((n, n), dtype=np.float64)
    # Note: rotating FLAIR by +ang CCW in cv2.getRotationMatrix2D moves vector at CW angle `ang` up to 12 o'clock!
    for j in range(n):
        for sc in scales:
            for ang in range(0, 360, 10):
                M = cv2.getRotationMatrix2D((w / 2, h / 2), float(ang), sc)
                rim = cv2.warpAffine(fls[j], M, (w, h), flags=cv2.INTER_LINEAR)
                ff = np.fft.rfft2(feat_fn(rim, 64))
                cc = np.fft.irfft2((t1_fft * np.conj(ff)[None, ...]).sum(axis=1), s=(64, 64))
                mx = np.fft.fftshift(cc, axes=(1, 2))[:, 20:44, 20:44].max(axis=(1, 2))
                better = mx > S[:, j]
                S[better, j] = mx[better]
                best_ang[better, j] = float(ang)
    ri, ci = linear_sum_assignment(-S)
    # ci[k] = scan index matched to patient ri[k]
    scans_out = {}
    for p_i, s_j in zip(ri, ci):
        scans_out[sids[s_j]] = {
            "patient_id": pids[p_i],
            "anterior_angle_deg": float(best_ang[p_i, s_j]),
            "superior_quadrant": predict_quad_from_t1_stats(t1s[p_i], "least_csf"),
        }
    return {"scans": scans_out}


def run_keypoint_baseline(t1s, fls, pids, sids, kind="sift") -> dict:
    det = cv2.SIFT_create() if kind == "sift" else cv2.ORB_create(nfeatures=1000)
    norm = cv2.NORM_L2 if kind == "sift" else cv2.NORM_HAMMING
    bf = cv2.BFMatcher(norm)
    t1_d = [det.detectAndCompute(im, None)[1] for im in t1s]
    fl_d = [det.detectAndCompute(im, None)[1] for im in fls]
    n = len(t1s)
    S = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if t1_d[i] is None or fl_d[j] is None or len(t1_d[i]) < 2 or len(fl_d[j]) < 2:
                continue
            ms = bf.knnMatch(t1_d[i], fl_d[j], k=2)
            S[i, j] = sum(1 for pair in ms if len(pair) == 2 and pair[0].distance < 0.78 * pair[1].distance)
    ri, ci = linear_sum_assignment(-S)
    return {
        "scans": {
            sids[s_j]: {
                "patient_id": pids[p_i],
                "anterior_angle_deg": 0.0,
                "superior_quadrant": predict_quad_from_t1_stats(t1s[p_i], "brightest"),
            }
            for p_i, s_j in zip(ri, ci)
        }
    }


def main() -> None:
    pids, t1s, sids, fls = load_images()
    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        ws = root / "workspace"
        logs = root / "logs"
        ws.mkdir()

        # 1. NOP
        rw, rep = run_verifier(ws, logs)
        assert rw == 0
        print(f"[check] NOP                         : reward={rw} ({rep.get('error')})")

        # 2. Blind text-only identity baseline
        sub_txt = {
            "scans": {
                f"scan_{i:02d}": {
                    "patient_id": f"patient_{i:02d}",
                    "anterior_angle_deg": 0.0,
                    "superior_quadrant": "top_left",
                }
                for i in range(1, 17)
            }
        }
        (ws / "answer.json").write_text(json.dumps(sub_txt), encoding="utf-8")
        rw, rep = run_verifier(ws, logs)
        assert rw == 0
        print(
            f"[check] Blind text-only             : reward={rw} "
            f"(id={rep['id_correct']}/16, ang={rep['angle_correct']}/16, quad={rep['quad_correct']}/16, full={rep['full_correct']}/16)"
        )
        (ws / "answer.json").unlink()

        # 3. Oracle
        env = os.environ.copy()
        env["VLE_WORKSPACE_DIR"] = str(ws)
        subprocess.run(["bash", str(SOL / "solve.sh")], env=env, check=True)
        rw, rep = run_verifier(ws, logs)
        assert rw == 1 and rep["full_correct"] == 16
        print(
            f"[check] Oracle                      : reward={rw} "
            f"(id={rep['id_correct']}/16, ang={rep['angle_correct']}/16, quad={rep['quad_correct']}/16, full={rep['full_correct']}/16)"
        )
        (ws / "answer.json").unlink()

        # 4. Classical CV & medical-registration baselines
        baselines = [
            ("SIFT + Ratio + Hung", lambda: run_keypoint_baseline(t1s, fls, pids, sids, "sift")),
            ("ORB + Ratio + Hung", lambda: run_keypoint_baseline(t1s, fls, pids, sids, "orb")),
            ("4-DoF 2D-FFT Raw-NCC + Hung", lambda: run_4dof_baseline(t1s, fls, pids, sids, lambda im, sz: raw_map(im, sz, False), scales=(0.92, 1.0, 1.08))),
            ("4-DoF 2D-FFT Inv-NCC + Hung", lambda: run_4dof_baseline(t1s, fls, pids, sids, lambda im, sz: raw_map(im, sz, True), scales=(0.92, 1.0, 1.08), t1_feat_fn=lambda im, sz: raw_map(im, sz, False))),
            ("3-Scale 4-DoF FFT-DarkCSF + Hung", lambda: run_4dof_baseline(t1s, fls, pids, sids, csf_map, scales=(0.92, 1.0, 1.08))),
            ("5-Scale 4-DoF FFT-MIND (MedIA12)", lambda: run_4dof_baseline(t1s, fls, pids, sids, mind_map)),
            ("5-Scale 4-DoF Soft-Vent+HighPass", lambda: run_4dof_baseline(t1s, fls, pids, sids, lambda im, sz: soft_vent_hp_map(im, sz, False), t1_feat_fn=lambda im, sz: soft_vent_hp_map(im, sz, True))),
            ("5-Scale 4-DoF FFT-CFOG + Hung", lambda: run_4dof_baseline(t1s, fls, pids, sids, cfog_map)),
        ]
        for label, fn in baselines:
            sub = fn()
            (ws / "answer.json").write_text(json.dumps(sub), encoding="utf-8")
            rw, rep = run_verifier(ws, logs)
            assert rw == 0, f"Baseline {label} passed unexpectedly!"
            print(
                f"[base]  {label:32s}: reward={rw} "
                f"(id={rep['id_correct']:2d}/16, ang={rep['angle_correct']:2d}/16, quad={rep['quad_correct']:2d}/16, full={rep['full_correct']:2d}/16)"
            )


if __name__ == "__main__":
    main()
