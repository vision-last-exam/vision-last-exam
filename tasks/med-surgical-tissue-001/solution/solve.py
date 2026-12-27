"""Blind pixel-only oracle for `med-surgical-tissue-001`.

Reads only /workspace/clips/clip_01.mp4 .. clip_07.mp4 and /workspace/seeds.json.
Tracks a dense 5x5 local grid around each frame-0 landmark across consecutive frames
using multi-scale pyramidal Lucas-Kanade optical flow with forward-backward consistency
filtering and robust median step updates.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import cv2
import numpy as np

LK_PARAMS = dict(
    winSize=(31, 31),
    maxLevel=4,
    criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01),
)
GRID_OFFS = np.array(
    [[dx, dy] for dx in (-16, -8, 0, 8, 16) for dy in (-16, -8, 0, 8, 16)],
    dtype=np.float32,
)


def track_clip(mp4_path: Path, seeds: dict[str, list[float]]) -> dict[str, list[float]]:
    cap = cv2.VideoCapture(str(mp4_path))
    if not cap.isOpened():
        raise RuntimeError(f'Cannot open {mp4_path}')
    grays = []
    while True:
        ok, im = cap.read()
        if not ok:
            break
        grays.append(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY))
    cap.release()
    T = len(grays)
    H, W = grays[0].shape

    out = {}
    for pid, (sx, sy) in sorted(seeds.items()):
        pts_g = (np.array([float(sx), float(sy)], dtype=np.float32)[None, :] + GRID_OFFS).reshape(-1, 1, 2)
        for t in range(T - 1):
            p1, st1, _ = cv2.calcOpticalFlowPyrLK(grays[t], grays[t + 1], pts_g, None, **LK_PARAMS)
            p0r, st0, _ = cv2.calcOpticalFlowPyrLK(grays[t + 1], grays[t], p1, None, **LK_PARAMS)
            fb = np.linalg.norm((pts_g - p0r).reshape(-1, 2), axis=1)
            good = (st1.ravel() == 1) & (st0.ravel() == 1) & (fb < 2.0)
            if good.sum() >= 5:
                dxy = np.median((p1[good] - pts_g[good]).reshape(-1, 2), axis=0)
            elif (st1.ravel() == 1).sum() >= 1:
                g2 = st1.ravel() == 1
                dxy = np.median((p1[g2] - pts_g[g2]).reshape(-1, 2), axis=0)
            else:
                dxy = np.zeros(2, dtype=np.float32)
            center = pts_g.reshape(-1, 2).mean(axis=0) + dxy
            center[0] = float(np.clip(center[0], 0.0, W - 1.0))
            center[1] = float(np.clip(center[1], 0.0, H - 1.0))
            pts_g = (center[None, :] + GRID_OFFS).reshape(-1, 1, 2)
        final_xy = pts_g.reshape(-1, 2).mean(axis=0)
        out[pid] = [round(float(np.clip(final_xy[0], 0.0, W - 1.0)), 1),
                    round(float(np.clip(final_xy[1], 0.0, H - 1.0)), 1)]
    return out


def main():
    ws = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('/workspace')
    seeds_all = json.loads((ws / 'seeds.json').read_text(encoding='utf-8'))
    clips_out = {}
    for cid in sorted(seeds_all.keys()):
        clips_out[cid] = track_clip(ws / 'clips' / f'{cid}.mp4', seeds_all[cid])
    (ws / 'answer.json').write_text(json.dumps({'clips': clips_out}, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
