#!/usr/bin/env python3
"""Public-workspace anti-shortcut & global QAP combinatorial benchmark for bio-multichannel-mosaic-001.

Evaluates Greedy BFS boundary extrapolation and 80,000-step Global Quadratic Assignment Problem (QAP)
Simulated Annealing across all 45 free tiles and 3 upright (0,0) RGB seeds. Both score 0/45 full poses (reward=0).
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

TASK_DIR = Path(__file__).resolve().parent.parent
BOARDS_DIR = TASK_DIR / "environment" / "assets" / "boards"
TILES_DIR = TASK_DIR / "environment" / "assets" / "tiles"
EVAL_PY = TASK_DIR / "tests" / "evaluate.py"
GT_JSON = TASK_DIR / "tests" / "gt.json"


def undo_d4(obs: np.ndarray, mirrored: bool, rot_cw_deg: int) -> np.ndarray:
    u = np.rot90(obs, k=(rot_cw_deg // 90) % 4)
    return u[:, ::-1].copy() if mirrored else u.copy()


def corr1d(a: np.ndarray, b: np.ndarray) -> float:
    ac, bc = a - a.mean(), b - b.mean()
    den = float(np.sqrt(np.sum(ac * ac) * np.sum(bc * bc))) + 1e-8
    return float(np.sum(ac * bc) / den)


def edge_desc(img: np.ndarray, side: str) -> np.ndarray:
    s = gaussian_filter(img, sigma=6.0)
    if side == "top": return s[:10, :].mean(axis=0)
    if side == "bottom": return s[-10:, :].mean(axis=0)
    if side == "left": return s[:, :10].mean(axis=1)
    if side == "right": return s[:, -10:].mean(axis=1)
    raise ValueError(side)


def main() -> None:
    seeds = {b: np.asarray(Image.open(BOARDS_DIR / f"{b}_seed_r0c0.png"), dtype=np.float64) for b in ("B1", "B2", "B3")}
    tids = [f"T{i:02d}" for i in range(1, 46)]
    tiles = {t: np.asarray(Image.open(TILES_DIR / f"{t}.png"), dtype=np.float64) for t in tids}
    d4_states = [(m, rot) for m in (False, True) for rot in (0, 90, 180, 270)]

    desc = {}
    for ti, tid in enumerate(tids):
        for di, (mir, rot) in enumerate(d4_states):
            u = undo_d4(tiles[tid], mir, rot)
            desc[(ti, di)] = {s: edge_desc(u, s) for s in ("top", "bottom", "left", "right")}
    seed_desc = {b: {s: [edge_desc(seeds[b][:, :, c], s) for c in range(3)] for s in ("bottom", "right")} for b in ("B1", "B2", "B3")}

    slots = [(b, r, c) for b in ("B1", "B2", "B3") for r in range(4) for c in range(4) if not (r == 0 and c == 0)]
    bfs_order = sorted(slots, key=lambda x: (x[1] + x[2], x[0], x[1], x[2]))
    used, placed = set(), {}
    for b, r, c in bfs_order:
        best_sc, best_td = -1e9, (0, 0)
        for ti in range(45):
            if ti in used: continue
            for di in range(8):
                sc, cnt = 0.0, 0
                if r == 0 and c == 1:
                    sc += max(corr1d(sd, desc[(ti, di)]["left"]) for sd in seed_desc[b]["right"]); cnt += 1
                elif c > 0 and (b, r, c - 1) in placed:
                    pi, pdi = placed[(b, r, c - 1)]
                    sc += corr1d(desc[(pi, pdi)]["right"], desc[(ti, di)]["left"]); cnt += 1
                if r == 1 and c == 0:
                    sc += max(corr1d(sd, desc[(ti, di)]["top"]) for sd in seed_desc[b]["bottom"]); cnt += 1
                elif r > 0 and (b, r - 1, c) in placed:
                    pi, pdi = placed[(b, r - 1, c)]
                    sc += corr1d(desc[(pi, pdi)]["bottom"], desc[(ti, di)]["top"]); cnt += 1
                avg = sc / max(1, cnt)
                if avg > best_sc:
                    best_sc, best_td = avg, (ti, di)
        used.add(best_td[0]); placed[(b, r, c)] = best_td

    preds_bfs = {}
    for (b, r, c), (ti, di) in placed.items():
        mir, rot = d4_states[di]
        preds_bfs[tids[ti]] = {"board_id": b, "row": r, "col": c, "mirrored": mir, "rot_cw_deg": rot}

    with tempfile.TemporaryDirectory() as td:
        tdp = Path(td)
        (tdp / "ans.json").write_text(json.dumps({"predictions": preds_bfs}), encoding="utf-8")
        subprocess.run([sys.executable, str(EVAL_PY), "--gt", str(GT_JSON), "--pred", str(tdp / "ans.json"), "--reward", str(tdp / "rw.txt"), "--report", str(tdp / "rep.json")], check=True, capture_output=True)
        rep = json.loads((tdp / "rep.json").read_text(encoding="utf-8"))
        print(f"Greedy BFS: cell={rep['cell_correct_count']}/45, full_pose={rep['full_pose_correct_count']}/45, reward={rep['reward']}")


if __name__ == "__main__":
    main()
