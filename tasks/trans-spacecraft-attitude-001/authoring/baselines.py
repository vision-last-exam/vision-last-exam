"""Asset-only matched contour baselines. All use the same camera and surface clouds."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import reference_solver as reg


def features(a):
    v = a.astype(np.float32) - 128
    smooth = reg.blur(v, 1.2)
    magnitude = np.abs(smooth)
    grad = cv2.magnitude(cv2.Sobel(smooth, -1, 1, 0), cv2.Sobel(smooth, -1, 0, 1))
    edges = cv2.Canny(cv2.GaussianBlur(a, (5, 5), 1.1), 40, 100, L2gradient=True)
    dist = cv2.distanceTransform(255 - edges, cv2.DIST_L2, 5)
    return {
        "unsigned_events": np.abs(v),
        "canny": edges.astype(np.float32) / 255,
        "chamfer": np.maximum(0, 6 - dist),
        "sobel": grad,
        "local_rms": np.sqrt(reg.blur(v * v, 1.5)),
        "coherent_polarity": magnitude,
        "log_response": np.abs(cv2.Laplacian(smooth, -1, ksize=3)),
        "matched_energy": reg.energy(a),
    }


def run(workspace, out):
    offsets, models, bank = reg.load(workspace)
    answers = defaultdict(list)
    for index, top in enumerate(offsets):
        a = reg.read(workspace, index)
        for method, feature in features(a).items():
            # Every variant performs the complete rotation/translation search.
            # Four also refine multiple basins with a continuous perspective fit.
            if method in {
                "chamfer",
                "unsigned_events",
                "coherent_polarity",
                "matched_energy",
            }:
                ranked, seeds = reg.solve(
                    a, models, bank, top, depth=4, feature=lambda _, feature=feature: feature
                )
                if method == "matched_energy":
                    # Compare the single best coarse fixture followed by pose refinement.
                    winner = seeds[0][1] // reg.STEPS
                    _, k, p = next(x for x in ranked if x[1] == winner)
                    name = "lock_coarse_profile"
                else:
                    _, k, p = ranked[0]
                    name = method + "_refined"
                answers[name].append(reg.prediction(models, k, p))
            else:
                e = np.zeros((560, 592), np.float32)
                e[top : top + len(a)] = feature
                seeds = reg.grid(e, bank, top, top + len(a))
            _, pose_id, p = seeds[0]
            answers[method + "_grid"].append(
                reg.prediction(models, pose_id // reg.STEPS, p)
            )
    out.mkdir(parents=True, exist_ok=True)
    for name, frames in answers.items():
        (out / (name + ".json")).write_text(json.dumps({"frames": frames}) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("workspace", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    run(args.workspace, args.out)
