#!/usr/bin/env bash
set -euo pipefail
exec "${VLE_PYTHON:-python3}" - <<'PY'
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import cv2
import numpy as np

ws = Path(os.environ.get("VLE_WORKSPACE_DIR") or os.environ.get("WORKSPACE_DIR") or "/workspace")
FFMPEG = os.environ.get("VLE_FFMPEG") or shutil.which("ffmpeg")
if not FFMPEG:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
seeds = json.loads((ws / "seeds.json").read_text(encoding="utf-8"))["clips"]


def decode_h264_bitexact(mp4_path: Path, width: int, height: int) -> list[np.ndarray]:
    raw = subprocess.run(
        [FFMPEG, "-v", "error", "-i", str(mp4_path), "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        capture_output=True, check=True,
    ).stdout
    fsz = height * width * 3 // 2
    n = len(raw) // fsz
    yuvs = np.frombuffer(raw[: n * fsz], dtype=np.uint8).reshape(n, height * 3 // 2, width)
    return [cv2.cvtColor(y, cv2.COLOR_YUV2BGR_I420) for y in yuvs]


def track_clip(frames: list[np.ndarray], clip_seeds: list[dict]) -> dict[str, list[float]]:
    N = len(frames)
    H, W = frames[0].shape[:2]
    bg = np.percentile(np.stack(frames[:: max(1, N // 22)], axis=0).astype(np.float32), 12, axis=0)
    fgs = [np.clip(fr.astype(np.float32) - bg, 0.0, 255.0) for fr in frames]

    pad0 = cv2.copyMakeBorder(fgs[0], 70, 70, 70, 70, cv2.BORDER_REPLICATE)
    tracks = []
    for sd in clip_seeds:
        sid = sd["sheep_id"]
        cx0, cy0 = float(sd["init_center"][0]), float(sd["init_center"][1])
        bw0, bh0 = float(sd["init_box"][2]), float(sd["init_box"][3])
        rw = max(10, min(28, int(round(bw0 * 0.45))))
        rh = max(12, min(36, int(round(bh0 * 0.45))))
        ix, iy = int(round(cx0)) + 70, int(round(cy0)) + 70
        tmpl = pad0[iy - rh: iy + rh + 1, ix - rw: ix + rw + 1].copy()
        yy, xx = np.ogrid[-rh: rh + 1, -rw: rw + 1]
        ell = ((xx / (rw + 0.5)) ** 2 + (yy / (rh + 0.5)) ** 2 <= 1.0).astype(np.float32)
        ell = cv2.GaussianBlur(ell, (0, 0), 2.0)
        m3 = np.repeat(ell[..., None], 3, axis=2)
        tracks.append([sid, cx0, cy0, 0.0, 0.0, rw, rh, tmpl, m3])

    S = 26
    for t in range(1, N):
        pad = cv2.copyMakeBorder(fgs[t], 70, 70, 70, 70, cv2.BORDER_REPLICATE)
        med_vx = float(np.median([tr[3] for tr in tracks])) if t > 1 else 0.0
        med_vy = float(np.median([tr[4] for tr in tracks])) if t > 1 else 0.0
        for tr in tracks:
            sid, x, y, vx, vy, rw, rh, tmpl, m3 = tr
            px = x + (0.65 * vx + 0.20 * med_vx)
            py = y + (0.65 * vy + 0.20 * med_vy)
            cx, cy = int(round(np.clip(px, 0, W - 1))), int(round(np.clip(py, 0, H - 1)))
            roi = pad[cy + 70 - rh - S: cy + 70 + rh + S + 1, cx + 70 - rw - S: cx + 70 + rw + S + 1]
            res = cv2.matchTemplate(roi, tmpl, cv2.TM_CCORR_NORMED, mask=m3)
            res = np.nan_to_num(res, nan=-1.0, posinf=-1.0, neginf=-1.0)
            ry, rx = np.indices(res.shape, dtype=np.float32)
            dist2 = (cx - S + rx - px) ** 2 + (cy - S + ry - py) ** 2
            score = res - 0.00050 * dist2
            my, mx = np.unravel_index(int(np.argmax(score)), score.shape)
            nx = float(cx - S + mx)
            ny = float(cy - S + my)
            tr[3] = 0.50 * vx + 0.50 * (nx - x)
            tr[4] = 0.50 * vy + 0.50 * (ny - y)
            tr[1], tr[2] = nx, ny
            if res[my, mx] > 0.72 and 0.0 <= nx < W and 0.0 <= ny < H:
                ix2, iy2 = int(round(nx)) + 70, int(round(ny)) + 70
                tr[7] = 0.82 * tmpl + 0.18 * pad[iy2 - rh: iy2 + rh + 1, ix2 - rw: ix2 + rw + 1]

    return {tr[0]: [round(float(tr[1]), 1), round(float(tr[2]), 1)] for tr in tracks}


out = {}
for fid in sorted(seeds.keys()):
    cfg = seeds[fid]
    frames = decode_h264_bitexact(ws / cfg["file"], int(cfg["width"]), int(cfg["height"]))
    out[fid] = track_clip(frames, cfg["sheep"])

(ws / "answer.json").write_text(json.dumps({"clips": out}, indent=2) + "\n", encoding="utf-8")
PY
