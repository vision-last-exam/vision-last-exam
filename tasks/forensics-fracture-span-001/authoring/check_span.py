"""Compare the reconstructed origins and orientations with all original registered fragments.
Run from the task root with the same extracted directory as recompute.py.
"""

from pathlib import Path
import json, sys, runpy
import numpy as np
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path("solution").resolve()))
import solve

base = Path("environment/assets")
links = json.loads(Path("authoring/candidates.json").read_text())
# Record the assembled poses for each candidate endpoint before opening the original scans.
poses = []
tree = solve.tree


def remember(rows, pen=40):
    pose, used = tree(rows, pen)
    if any("A" in row[2] for row in rows):
        poses.append((pose, used))
    return pose, used


solve.tree = remember
rank, core, gap = solve.attach(links, base)
solve.tree = tree


def best_pose(v):
    return next(pose for pose, used in poses if np.linalg.norm(pose["A"][1] - v) < 1e-7)


best = best_pose(rank[0][1])
source = runpy.run_path("authoring/recompute.py")
rot = source["rot"]
marks = source["marks"]
pts = source["pts"]


def expected(k):
    return rot["M"] @ rot[k].T, rot["M"] @ (marks[k] - marks["M"])


print("fragment, position error, rotation error (degrees)")
for k in solve.TAGS:
    U, x = expected(k)
    V, y = best[k]
    print(
        k,
        round(float(np.linalg.norm(x - y)), 4),
        round(float(np.rad2deg(Rotation.from_matrix(U.T @ V).magnitude())), 4),
    )
centres = rot["M"] @ (pts["A"].mean(0) - pts["M"].mean(0))
print(
    "Centroid difference instead of origin difference",
    centres,
    "error",
    np.linalg.norm(centres - expected("A")[1]),
)
print("Retained endpoint proposals, local penalty included")
for score, v, k, h, bad in rank[:6]:
    print(
        k,
        round(float(score), 7),
        v.round(3),
        "span error",
        round(float(np.linalg.norm(v - expected("A")[1])), 3),
    )
