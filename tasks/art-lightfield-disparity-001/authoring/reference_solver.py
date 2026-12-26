#!/usr/bin/env python3
"""Blind unsupervised reference solver for art-lightfield-disparity-001.

Reads ONLY /workspace/queries.json and /workspace/scene_{A,B}/view_*.png (zero access to tests/gt.json):
1. Recovers each 5x5 shuffled sub-aperture camera grid via dense optical-flow parallax ratios anchored
   by center_view (2, 2) and top_left_view (0, 0).
2. Estimates signed sub-pixel disparity at all 16 query points via occlusion-robust L1-trimmed
   multi-view photo-consistency across the reconstructed 5x5 4D light-field array.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def solve_workspace(workspace: Path, out_json: Path) -> None:
    queries = json.loads((workspace / "queries.json").read_text(encoding="utf-8"))
    answer: dict = {"scenes": {}}

    for sname, scfg in queries["scenes"].items():
        sdir = workspace / sname
        center_id = scfg["center_view"]
        tl_id = scfg["top_left_view"]

        rgb_map: dict[str, np.ndarray] = {}
        gray_map: dict[str, np.ndarray] = {}
        for i in range(1, 26):
            vid = f"view_{i:02d}"
            arr = np.array(Image.open(sdir / f"{vid}.png"), dtype=np.float32)
            rgb_map[vid] = arr
            gray_map[vid] = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)

        g_center = gray_map[center_id]
        # Compute median scene optical flow vector (dx, dy) from center_view (2, 2) to every view:
        # Since x_{r,c} = x - (c - 2)*d, flow dx = -(c - 2)*<d> and dy = -(r - 2)*<d>.
        # For top_left_view (r=0, c=0), dx_tl = +2*<d> and dy_tl = +2*<d>, so:
        #   c = 2 - 2 * (dx / dx_tl),   r = 2 - 2 * (dy / dy_tl)  (exact cancellation of <d> sign & magnitude!)
        flows: dict[str, tuple[float, float]] = {}
        for vid, gv in gray_map.items():
            if vid == center_id:
                flows[vid] = (0.0, 0.0)
                continue
            fl = cv2.calcOpticalFlowFarneback(g_center, gv, None, 0.5, 3, 25, 3, 5, 1.2, 0)
            dx = float(np.median(fl[32:-32, 32:-32, 0]))
            dy = float(np.median(fl[32:-32, 32:-32, 1]))
            flows[vid] = (dx, dy)

        dx_tl, dy_tl = flows[tl_id]
        step_x = -dx_tl / 2.0
        step_y = -dy_tl / 2.0

        # Assign bijectively to the 25 grid slots (r, c) by minimum squared distance to (r*step_y, c*step_x)
        grid = [["" for _ in range(5)] for _ in range(5)]
        candidates = []
        for vid, (dx, dy) in flows.items():
            est_c = 2.0 + dx / step_x
            est_r = 2.0 + dy / step_y
            for r in range(5):
                for c in range(5):
                    cost = (est_r - r) ** 2 + (est_c - c) ** 2
                    candidates.append((cost, vid, r, c))
        candidates.sort()
        used_v: set[str] = set()
        used_rc: set[tuple[int, int]] = set()
        for _, vid, r, c in candidates:
            if vid not in used_v and (r, c) not in used_rc:
                grid[r][c] = vid
                used_v.add(vid)
                used_rc.add((r, c))

        views_5x5 = np.zeros((5, 5, *rgb_map[center_id].shape), dtype=np.float32)
        for r in range(5):
            for c in range(5):
                views_5x5[r, c] = rgb_map[grid[r][c]]

        center_rgb = views_5x5[2, 2]
        coarse_d = np.linspace(-4.5, 3.5, 161, dtype=np.float32)
        disparities: dict[str, float] = {}

        for pt in scfg["query_points"]:
            pid = pt["id"]
            px, py = int(pt["x"]), int(pt["y"])
            patch0 = center_rgb[py - 3 : py + 4, px - 3 : px + 4]
            yy, xx = np.mgrid[py - 3 : py + 4, px - 3 : px + 4].astype(np.float32)

            def eval_grid(d_grid: np.ndarray) -> float:
                best_cost = float("inf")
                best_d = 0.0
                for d in d_grid:
                    verrs = []
                    for r in range(5):
                        for c in range(5):
                            if r == 2 and c == 2:
                                continue
                            mx = (xx - (c - 2) * d).astype(np.float32)
                            my = (yy - (r - 2) * d).astype(np.float32)
                            samp = cv2.remap(views_5x5[r, c], mx, my, cv2.INTER_LINEAR)
                            verrs.append(float(np.mean(np.abs(samp - patch0))))
                    verrs.sort()
                    # Best 10 of 24 off-center views rejects foreground occluder slats!
                    c_val = float(np.mean(verrs[:10]))
                    if c_val < best_cost:
                        best_cost = c_val
                        best_d = float(d)
                return best_d

            d0 = eval_grid(coarse_d)
            fine_d = np.linspace(d0 - 0.15, d0 + 0.15, 121, dtype=np.float32)
            d_final = eval_grid(fine_d)
            disparities[pid] = round(d_final, 4)

        answer["scenes"][sname] = {
            "camera_grid": grid,
            "disparities": disparities,
        }

    out_json.write_text(json.dumps(answer, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default="/workspace")
    ap.add_argument("--output", default="/workspace/answer.json")
    args = ap.parse_args()
    solve_workspace(Path(args.workspace), Path(args.output))


if __name__ == "__main__":
    main()
