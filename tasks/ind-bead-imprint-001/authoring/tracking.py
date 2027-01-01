"""Compare local tracking and pose-graph adjustment on the same contact normals."""
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import compute


def paths(run):
    slopes, masks = compute.read_run(ROOT / "environment" / "assets", run)
    keys = np.linspace(0, len(masks) - 1, 6).round().astype(int)
    edges, chain, _ = compute.estimate(slopes, masks, keys, bidir=True)
    joined = compute.relax(edges, chain, {0: np.eye(3)})
    # Anchor each frame only to the first, keeping the local initialization.
    direct = chain.copy()
    for i, j, relative, _error, _overlap in edges[len(chain)-1::2]:
        if i == 0:
            direct[j] = relative
    return chain, direct, joined


def summarize(keys, err):
    worst = int(np.argmax(err))
    return dict(within_8=int(np.sum(err <= 8)), total=len(keys),
                rms_deg=round(float(np.sqrt(np.mean(err ** 2))), 5),
                peak_deg=round(float(err[worst]), 5), peak_frame=keys[worst])


def evaluate():
    cv.setNumThreads(1)
    tracks = {r: paths(r) for r in "ABCDEF"}
    # Read the motion capture only after all three trajectory estimates are fixed.
    truth = json.loads((ROOT / "tests" / "gt.json").read_text(encoding="utf-8"))
    keys = sorted(truth)
    target = Rotation.from_rotvec([truth[k] for k in keys], degrees=True)
    errors = {}
    for i, name in enumerate(("adjacent", "to_start", "overlaps")):
        mats = [tracks[k[0]][i][int(k[1:])] for k in keys]
        errors[name] = np.degrees((target.inv() * Rotation.from_matrix(mats)).magnitude())
    summary = {k: summarize(keys, v) for k, v in errors.items()}
    summary["runs"] = {}
    for run in tracks:
        keep = [i for i, k in enumerate(keys) if k.startswith(run)]
        summary["runs"][run] = {
            name: summarize([keys[i] for i in keep], err[keep])
            for name, err in errors.items()
        }
    summary["at_adjacent_peak_deg"] = {
        name: round(float(err[errors["adjacent"].argmax()]), 5)
        for name, err in errors.items()
    }
    return summary


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
