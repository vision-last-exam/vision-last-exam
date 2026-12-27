#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
import json, os
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))


def box_wiener(x: np.ndarray, k: int = 5, s2: float = 9.0) -> np.ndarray:
    mu = cv2.blur(x, (k, k))
    mu2 = cv2.blur(x * x, (k, k))
    var = np.maximum(0.0, mu2 - mu * mu)
    return x - (mu + (np.maximum(0.0, var - s2) / (var + 1e-6)) * (x - mu))


def extract_prnu(im: np.ndarray) -> np.ndarray:
    chs = []
    for c in range(3):
        x = im[:, :, c].astype(np.float32)
        w = box_wiener(x, 5, 9.0) * (x / 255.0)
        # Suppress 8x8 JPEG block-grid periodicity per coset
        for oy in range(8):
            for ox in range(8):
                w[oy::8, ox::8] -= w[oy::8, ox::8].mean()
        # Suppress linear row/column CMOS banding
        w -= w.mean(axis=1, keepdims=True)
        w -= w.mean(axis=0, keepdims=True)
        w -= w.mean()
        w /= (float(np.std(w)) + 1e-6)
        chs.append(w)
    return np.stack(chs, axis=0)


cam_ids = [f"cam_{i:02d}" for i in range(1, 17)]
probe_ids = [f"probe_{i:02d}" for i in range(1, 17)]

R = []
for cid in cam_ids:
    ims = [cv2.imread(str(WS / "ref" / f"{cid}_{j}.jpg")).astype(np.float32) for j in (1, 2, 3)]
    R.append(extract_prnu(np.mean(ims, axis=0)))
T = []
for pid in probe_ids:
    ims = [cv2.imread(str(WS / "probes" / f"{pid}_{s}.jpg")).astype(np.float32) for s in ("a", "b")]
    T.append(extract_prnu(np.mean(ims, axis=0)))

R_arr = np.stack(R, axis=0)
T_arr = np.stack(T, axis=0)
R_arr -= R_arr.mean(axis=0, keepdims=True)
T_arr -= T_arr.mean(axis=0, keepdims=True)
for i in range(16):
    R_arr[i] /= (float(np.std(R_arr[i])) + 1e-6)
    T_arr[i] /= (float(np.std(T_arr[i])) + 1e-6)

ncc = (R_arr.reshape(16, -1) @ T_arr.reshape(16, -1).T) / R_arr[0].size
ri, cj = linear_sum_assignment(-ncc)
out = {probe_ids[c]: cam_ids[r] for r, c in zip(ri, cj)}
(WS / "answer.json").write_text(json.dumps({"attributions": dict(sorted(out.items()))}, indent=2) + "\n", encoding="utf-8")
PY
