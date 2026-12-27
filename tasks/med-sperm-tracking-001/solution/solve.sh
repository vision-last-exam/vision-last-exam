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

W_OUT, H_OUT = 1280, 1024


def decode_y_bitexact(mp4_path: Path) -> list[np.ndarray]:
    """Decode bit-exact full-resolution ITU-T H.264 Y (luma) plane (zero libswscale drift)."""
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(mp4_path), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        capture_output=True, check=True,
    ).stdout
    fsz = H_OUT * W_OUT * 3 // 2
    n = len(raw) // fsz
    buf = np.frombuffer(raw, dtype=np.uint8).reshape(n, fsz)
    return [buf[i, :H_OUT * W_OUT].reshape(H_OUT, W_OUT) for i in range(n)]


def detect_dog_peaks(gray_u8: np.ndarray, thr: float = 8.0) -> list[tuple[float, float, float]]:
    H, W = gray_u8.shape
    g = gray_u8.astype(np.float32)
    dog = cv2.GaussianBlur(g, (31, 31), 9.0) - cv2.GaussianBlur(g, (7, 7), 1.8)
    dil = cv2.dilate(dog, np.ones((9, 9), np.uint8))
    pk = (dog == dil) & (dog > thr)
    ys, xs = np.where(pk)
    dets = []
    for y, x in zip(ys, xs):
        if 4 <= y < H - 4 and 4 <= x < W - 4:
            patch = np.maximum(0.0, dog[y - 3:y + 4, x - 3:x + 4])
            s = float(patch.sum()) + 1e-6
            gy, gx = np.mgrid[y - 3:y + 4, x - 3:x + 4]
            dets.append((float((patch * gx).sum() / s), float((patch * gy).sum() / s), float(dog[y, x])))
    return dets


seeds = json.loads((WS / "seeds.json").read_text(encoding="utf-8"))["samples"]
out_samples = {}

for sid in sorted(seeds.keys()):
    mp4_path = WS / "clips" / f"{sid}.mp4"
    y_frames = decode_y_bitexact(mp4_path)
    dets_all = [detect_dog_peaks(f, thr=8.0) for f in y_frames]
    init_dets = [d for d in dets_all[0] if d[2] >= 10.5]
    K = len(init_dets)
    pos = np.array([[d[0], d[1]] for d in init_dets], dtype=np.float64)
    vel = np.zeros((K, 2), dtype=np.float64)
    miss = np.zeros(K, dtype=np.int32)
    p0 = pos.copy()

    for t in range(1, len(y_frames)):
        darr = np.array([[d[0], d[1]] for d in dets_all[t]], dtype=np.float64)
        pred = pos + vel * np.where(miss == 0, 0.90, 0.75)[:, None]
        C = np.full((K, len(darr)), 1e6)
        for k in range(K):
            gate = 13.0 + min(14.0, miss[k] * 3.0)
            ds = np.linalg.norm(darr - pred[k], axis=1)
            ok = np.where(ds < gate)[0]
            if len(ok):
                svs = (darr[ok] - pos[k]) / (miss[k] + 1.0)
                C[k, ok] = ds[ok] + 0.6 * np.linalg.norm(svs - vel[k], axis=1)
        ri, cj = linear_sum_assignment(C)
        matched = set()
        for k, j in zip(ri, cj):
            if C[k, j] < 500.0:
                sv = (darr[j] - pos[k]) / (miss[k] + 1.0)
                vel[k] = 0.78 * vel[k] + 0.22 * sv
                pos[k] = darr[j]
                miss[k] = 0
                matched.add(k)
        for k in range(K):
            if k not in matched:
                miss[k] += 1
                pos[k] = pred[k]
                vel[k] *= 0.88

    s_out = {}
    for cid, (sx, sy) in sorted(seeds[sid].items()):
        bk = int(np.argmin(np.linalg.norm(p0 - [sx, sy], axis=1)))
        ex = float(np.clip(pos[bk, 0], 0.0, W_OUT - 1.0))
        ey = float(np.clip(pos[bk, 1], 0.0, H_OUT - 1.0))
        s_out[cid] = [round(ex, 1), round(ey, 1)]
    out_samples[sid] = s_out

(WS / "answer.json").write_text(json.dumps({"samples": out_samples}, indent=2) + "\n", encoding="utf-8")
PY
