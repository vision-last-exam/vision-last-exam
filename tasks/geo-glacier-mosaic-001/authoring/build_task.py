#!/usr/bin/env python3
"""Deterministic builder for geo-glacier-mosaic-001 assets and ground truth.

Reproduces the exact 25 metadata-stripped 332x332 PNG tiles and tests/gt.json
from the Public Domain USGS/NASA Earth as Art Malaspina Glacier Landsat 7 scene.
"""

from __future__ import annotations

import argparse
import json
import os
import cv2
import numpy as np

SEED = 2027010299
CROP_Y0, CROP_Y1 = 350, 3463
CROP_X0, CROP_X1 = 450, 3563
TARGET_SIZE = 1800
GRID_N = 5
CELL_SIZE = 360
ERODE_PX = 14  # 28-px missing gap between every adjacent tile pair -> 332x332 tiles


def build(source_jpg: str, task_dir: str) -> None:
    im_raw = cv2.imread(source_jpg, cv2.IMREAD_COLOR)
    if im_raw is None:
        raise FileNotFoundError(f"Could not read source image: {source_jpg}")

    # Non-integer Lanczos resampling (3113 -> 1800) completely eliminates source 8x8 JPEG DCT grid.
    crop = im_raw[CROP_Y0:CROP_Y1, CROP_X0:CROP_X1]
    sub = cv2.resize(crop, (TARGET_SIZE, TARGET_SIZE), interpolation=cv2.INTER_LANCZOS4)

    # Forensic assertion: verify zero 8x8 block periodicity remains
    gray = cv2.cvtColor(sub, cv2.COLOR_BGR2GRAY).astype(np.float32)
    dx = np.abs(np.diff(gray, axis=1)).mean(axis=0)
    dy = np.abs(np.diff(gray, axis=0)).mean(axis=1)
    m8x = np.array([dx[k::8].mean() for k in range(8)])
    m8y = np.array([dy[k::8].mean() for k in range(8)])
    rx = float(np.std(m8x) / np.mean(m8x))
    ry = float(np.std(m8y) / np.mean(m8y))
    assert rx < 0.005 and ry < 0.005, f"8x8 JPEG block grid detected (rx={rx:.5f}, ry={ry:.5f})"

    tiles_dir = os.path.join(task_dir, "environment", "assets", "tiles")
    os.makedirs(tiles_dir, exist_ok=True)
    os.makedirs(os.path.join(task_dir, "tests"), exist_ok=True)

    rng = np.random.default_rng(SEED)
    orig_cells = [(r, c) for r in range(GRID_N) for c in range(GRID_N)]
    perm_other = [orig_cells[1:][i] for i in rng.permutation(GRID_N * GRID_N - 1)]
    ordered_cells = [(0, 0)] + perm_other

    gt_placements = {}
    for idx, (r, c) in enumerate(ordered_cells):
        tname = f"tile_{idx + 1:02d}.png"
        tile = sub[
            r * CELL_SIZE + ERODE_PX : (r + 1) * CELL_SIZE - ERODE_PX,
            c * CELL_SIZE + ERODE_PX : (c + 1) * CELL_SIZE - ERODE_PX,
        ]
        applied_k = 0 if idx == 0 else int(rng.integers(0, 4))
        rot_tile = np.rot90(tile, applied_k)
        cv2.imwrite(os.path.join(tiles_dir, tname), rot_tile)
        gt_placements[tname] = {
            "row": int(r),
            "col": int(c),
            "rotate_ccw_deg": int(((4 - applied_k) % 4) * 90),
        }

    gt_path = os.path.join(task_dir, "tests", "gt.json")
    with open(gt_path, "w", encoding="utf-8") as f:
        json.dump({"placements": gt_placements}, f, indent=2, sort_keys=True)
        f.write("\n")
    print(f"Built 25 tiles ({tile.shape[1]}x{tile.shape[0]}) + gt.json (mod8 rx={rx:.5f}, ry={ry:.5f})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="Path to Malaspina_Glacier,_Alaska_(2749).jpg")
    ap.add_argument("--task-dir", required=True, help="Path to tasks/geo-glacier-mosaic-001")
    args = ap.parse_args()
    build(args.source, args.task_dir)
