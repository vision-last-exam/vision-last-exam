#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
import json, os, shutil, subprocess
from pathlib import Path
import cv2
import numpy as np
from scipy.optimize import linear_sum_assignment

WS = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
FFMPEG = os.environ.get("VLE_FFMPEG") or shutil.which("ffmpeg")
if not FFMPEG:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()

W_OUT, H_OUT = 640, 440


def decode_h264_bitexact(mp4_path: Path) -> list[np.ndarray]:
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(mp4_path), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        capture_output=True, check=True,
    ).stdout
    fsz = H_OUT * W_OUT * 3 // 2
    n = len(raw) // fsz
    yuvs = np.frombuffer(raw[:n * fsz], dtype=np.uint8).reshape(n, H_OUT * 3 // 2, W_OUT)
    return [cv2.cvtColor(y, cv2.COLOR_YUV2BGR_I420) for y in yuvs]


def detect_disks(im_bgr: np.ndarray) -> np.ndarray:
    b = im_bgr[:, :, 0].astype(np.float32)
    g = im_bgr[:, :, 1].astype(np.float32)
    r = im_bgr[:, :, 2].astype(np.float32)
    yel = 0.5 * (r + g) - b
    sm = cv2.GaussianBlur(yel, (7, 7), 1.6)
    dil = cv2.dilate(sm, np.ones((7, 7), np.uint8))
    pk = (sm == dil) & (sm > 42.0)
    ys, xs = np.where(pk)
    dets = []
    for y, x in zip(ys, xs):
        if 3 <= y < H_OUT - 3 and 3 <= x < W_OUT - 3:
            patch = np.maximum(0.0, sm[y - 2:y + 3, x - 2:x + 3])
            s = float(patch.sum()) + 1e-6
            gy, gx = np.mgrid[y - 2:y + 3, x - 2:x + 3]
            dets.append((float((patch * gx).sum() / s), float((patch * gy).sum() / s)))
    return np.array(dets, dtype=np.float64)


seeds = json.loads((WS / "seeds.json").read_text(encoding="utf-8"))["cycles"]
out_cycles = {}

for cid in sorted(seeds.keys()):
    frames = decode_h264_bitexact(WS / "clips" / f"{cid}.mp4")
    dets = [detect_disks(f) for f in frames]
    K = len(dets[0])
    pos = dets[0].copy()
    vel = np.zeros_like(pos)
    miss = np.zeros(K, dtype=np.int32)
    p0 = pos.copy()
    for t in range(1, len(dets)):
        darr = dets[t]
        pred = pos + vel * 0.65
        C = np.full((K, len(darr)), 1e6)
        for k in range(K):
            ds = np.linalg.norm(darr - pred[k], axis=1)
            ok = np.where(ds < 8.5)[0]
            C[k, ok] = ds[ok]
        ri, cj = linear_sum_assignment(C)
        matched = set()
        for k, j in zip(ri, cj):
            if C[k, j] < 500.0:
                sv = (darr[j] - pos[k]) / (miss[k] + 1.0)
                vel[k] = 0.5 * vel[k] + 0.5 * sv
                pos[k] = darr[j]
                miss[k] = 0
                matched.add(k)
        for k in range(K):
            if k not in matched:
                miss[k] += 1
                pos[k] = pred[k]
                vel[k] *= 0.8

    c_out = {}
    for did, (sx, sy) in sorted(seeds[cid].items()):
        bk = int(np.argmin(np.linalg.norm(p0 - [sx, sy], axis=1)))
        ex = float(np.clip(pos[bk, 0], 0.0, W_OUT - 1.0))
        ey = float(np.clip(pos[bk, 1], 0.0, H_OUT - 1.0))
        c_out[did] = [round(ex, 1), round(ey, 1)]
    out_cycles[cid] = c_out

(WS / "answer.json").write_text(json.dumps({"cycles": out_cycles}, indent=2) + "\n", encoding="utf-8")
PY
