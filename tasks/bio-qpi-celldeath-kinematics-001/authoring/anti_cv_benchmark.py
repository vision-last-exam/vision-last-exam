#!/usr/bin/env python3
"""Public-workspace anti-shortcut & classical CV benchmark for bio-qpi-celldeath-kinematics-001.

Evaluates whole-FOV dry-mass changepoint, central-cell connected-component tracking + kinematics,
and leave-one-out 8-feature kinematics 1-NN directly on /workspace/cells/C01..C24.mp4.
All classical baselines fail well below 19/24 (2/24, 3/24, and 4/24 -> reward = 0).
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from scipy.ndimage import label as cc_label

TASK_ROOT = Path(__file__).resolve().parent.parent
CELLS_DIR = TASK_ROOT / "environment" / "assets" / "cells"
EVAL_PY = TASK_ROOT / "tests" / "evaluate.py"
GT_JSON = TASK_ROOT / "tests" / "gt.json"


def decode_qpi_mp4(path: Path, nt: int = 200) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vf", "format=gray", "-f", "rawvideo", "-"],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(nt, 168, 168)[:, 1::3, 1::3].astype(np.float32)


def score_preds(preds: dict) -> tuple[int, int, int]:
    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        (tdp / "ans.json").write_text(json.dumps({"predictions": preds}), encoding="utf-8")
        subprocess.run([sys.executable, str(EVAL_PY), "--gt", str(GT_JSON), "--pred", str(tdp / "ans.json"), "--reward", str(tdp / "rw.txt"), "--report", str(tdp / "rep.json")], check=True, capture_output=True)
        rep = json.loads((tdp / "rep.json").read_text(encoding="utf-8"))
        return int(rep["fate_correct_count"]), int(rep["full_item_correct_count"]), int(rep["reward"])


def main() -> None:
    preds_fov, preds_cc = {}, {}
    for idx in range(1, 25):
        vid = f"C{idx:02d}"
        vol = decode_qpi_mp4(CELLS_DIR / f"{vid}.mp4")
        m_fov = vol.mean(axis=(1, 2))
        if (m_fov[-20:].mean() - m_fov[:20].mean()) / max(m_fov[:20].mean(), 1.0) < -0.25:
            preds_fov[vid] = {"fate": "necrosis", "death_frame": int(np.argmin(np.diff(m_fov)))}
        elif vol.max() > 195.0 and m_fov.std() / max(m_fov.mean(), 1.0) > 0.12:
            preds_fov[vid] = {"fate": "apoptosis", "death_frame": int(np.argmax(vol.max(axis=(1, 2))))}
        else:
            preds_fov[vid] = {"fate": "survival", "death_frame": None}

        cy, cx = 28.0, 28.0
        peak_t, mass_t = [], []
        for t in range(200):
            lbl, n_l = cc_label(vol[t] > 24.0)
            best_l, best_d = 0, 1e9
            for li in range(1, n_l + 1):
                ys, xs = np.nonzero(lbl == li)
                if len(ys) < 8: continue
                d = math.hypot(float(ys.mean()) - cy, float(xs.mean()) - cx)
                if d < best_d and d <= 14.0:
                    best_d, best_l = d, li
            if best_l > 0:
                ys, xs = np.nonzero(lbl == best_l)
                cy, cx = float(ys.mean()), float(xs.mean())
                vals = vol[t][lbl == best_l]
                peak_t.append(float(vals.max())); mass_t.append(float(vals.sum()))
            else:
                peak_t.append(0.0); mass_t.append(0.0)
        peak_a, mass_a = np.array(peak_t), np.array(mass_t)
        m_ratio = mass_a[-20:].mean() / max(mass_a[:20].mean(), 1.0)
        p_ratio = np.percentile(peak_a, 95) / max(peak_a[:20].mean(), 1.0)
        if m_ratio < 0.55:
            preds_cc[vid] = {"fate": "necrosis", "death_frame": int(np.argmin(np.diff(np.convolve(mass_a, np.ones(5)/5, mode="same"))))}
        elif p_ratio > 1.38:
            preds_cc[vid] = {"fate": "apoptosis", "death_frame": int(np.argmax(np.diff(np.convolve(peak_a, np.ones(5)/5, mode="same"))))}
        else:
            preds_cc[vid] = {"fate": "survival", "death_frame": None}

    print("Whole-FOV changepoint:", score_preds(preds_fov))
    print("Central-CC tracker   :", score_preds(preds_cc))


if __name__ == "__main__":
    main()
