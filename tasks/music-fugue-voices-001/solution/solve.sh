#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
import json, os, shutil, subprocess
from pathlib import Path
import cv2
import numpy as np

WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
FFMPEG = os.environ.get("VLE_FFMPEG") or shutil.which("ffmpeg")
if not FFMPEG:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

PLAYERS = ["violin_1", "violin_2", "viola", "cello"]
X_BOXES = [(15, 145, 165, 295), (155, 285, 175, 305), (300, 440, 175, 305), (480, 625, 200, 315)]


def decode_y_15fps(mp4_path: Path) -> np.ndarray:
    """Decode bit-exact H.264 Y plane (zero libswscale drift) and subsample to 15 fps."""
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(mp4_path), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        capture_output=True, check=True,
    ).stdout
    fsz = 360 * 640 * 3 // 2
    n = len(raw) // fsz
    buf = np.frombuffer(raw[:n * fsz], dtype=np.uint8).reshape(n, fsz)
    return buf[:, :360 * 640].reshape(n, 360, 640)[::2]


def bimodal_otsu_1d(vals: np.ndarray) -> float:
    s = np.sort(np.log(np.maximum(vals, 0.0) + 0.25))
    best_thr, best_var = float(np.median(s)), -1.0
    for i in range(2, len(s) - 2):
        lo, hi = s[:i], s[i:]
        w0, w1 = len(lo) / len(s), len(hi) / len(s)
        var = w0 * w1 * (float(hi.mean()) - float(lo.mean())) ** 2
        if var > best_var:
            best_var = var
            best_thr = 0.5 * (float(s[i - 1]) + float(s[i]))
    return float(np.exp(best_thr) - 0.25)


mp4s = sorted((WS / "clips").glob("seg_*.mp4"))
F_mat = np.zeros((len(mp4s), 4), dtype=np.float64)
for idx, mp4 in enumerate(mp4s):
    grays = decode_y_15fps(mp4)
    for k, (x0, x1, y0, y1) in enumerate(X_BOXES):
        mags = []
        for f in range(1, len(grays)):
            fl = cv2.calcOpticalFlowFarneback(
                grays[f - 1, y0:y1, x0:x1], grays[f, y0:y1, x0:x1],
                None, 0.5, 2, 11, 2, 5, 1.1, 0,
            )
            mags.append(float(np.percentile(np.hypot(fl[:, :, 0], fl[:, :, 1]), 96)))
        F_mat[idx, k] = float(np.percentile(mags, 30))

thrs = [bimodal_otsu_1d(F_mat[:, k]) for k in range(4)]
out = {}
for idx, mp4 in enumerate(mp4s):
    out[mp4.stem] = {PLAYERS[k]: bool(F_mat[idx, k] >= thrs[k]) for k in range(4)}

(WS / "answer.json").write_text(json.dumps({"segments": out}, indent=2) + "\n", encoding="utf-8")
PY
