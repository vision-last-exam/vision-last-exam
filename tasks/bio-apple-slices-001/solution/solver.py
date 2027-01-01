"""Order slice photographs using internal colour and cut structure."""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix

cv.setNumThreads(1)
GAPS = [f"{fruit}{depth:02d}" for fruit in "ABCDEF" for depth in (1, 4, 7)]
LOOSE = [f"Q{i+1:02d}" for i in range(36)]


def offset(key, depth):
    return f"{key[0]}{int(key[1:])+depth:02d}"


LABELS = GAPS + [offset(key, 3) for key in GAPS] + LOOSE


def read_images(root, width=110):
    photos = []
    for name in LABELS:
        frame = cv.imread(str(root / f"{name}.png"))
        photos.append(cv.resize(frame, (width, width), interpolation=cv.INTER_AREA))
    return np.array(photos, dtype=np.float64)


def difference(field):
    n = field.shape[1]
    x = np.arange(n) - (n - 1) / 2
    # Leave out the circular boundary and the holder.
    disk = np.hypot(x[:, None], x) < .445 * n
    view = np.stack([np.rot90(field, k, axes=(1, 2))[:, disk] for k in range(4)])
    view -= view.mean(axis=2, keepdims=True)
    view /= np.maximum(1e-12, np.linalg.norm(view, axis=2, keepdims=True))
    return 1 - np.einsum("ix,rjx->ijr", view[0], view, optimize=True)


def channels(images, radius=5.0):
    green, red = images[..., 1], images[..., 2]
    # Relative colour captures pale flesh versus brown core under nonuniform gain.
    colour = green / red.clip(min=1.0)
    smooth = np.stack([cv.GaussianBlur(f, (0, 0), radius) for f in green])
    # Suppress slow lighting drift to retain the small vascular and seed marks.
    return difference(colour), difference(green - smooth)


def candidates(distance):
    # A candidate fills one entire gap. Test every ordered pair and all 16
    # rotations against BOTH filed faces. Array axes are gap, photo 1, photo 2.
    start = np.arange(18)[:, None, None]
    first = np.arange(36)[None, :, None] + 36
    second = np.arange(36)[None, None, :] + 36
    costs = []
    for u in range(4):
        for v in range(4):
            # Difference uses a CCW rotation of the second argument.
            costs.append(distance[start, first, -u % 4]
                         + distance[first, second, (u - v) % 4]
                         + distance[second, start + 18, v])
    choices = np.array(costs).reshape(16, -1)
    g, i, j = np.indices((18, 36, 36)).reshape(3, -1)
    keep = i != j
    return choices[:, keep], g[keep], i[keep], j[keep]


def optimize(distance, audit=False):
    choices, gaps, left, right = candidates(distance)
    m = len(left)
    cost = choices.min(axis=0)
    rows = np.r_[gaps, left + 18, right + 18]
    a = coo_matrix((np.ones(3*m), (rows, np.tile(np.arange(m), 3))),
                   shape=(54, m)).tocsc()
    rules = [LinearConstraint(a, 1, 1)]

    def choose():
        res = milp(cost, constraints=rules, bounds=Bounds(0, 1),
                   integrality=np.ones(m), options={"mip_rel_gap": 1e-9})
        if not res.success:
            raise RuntimeError(res.message)
        return np.flatnonzero(res.x > .5), float(res.fun)

    selected, optimum = choose()
    answer = {}
    for k in selected:
        u, v = divmod(int(choices[:, k].argmin()), 4)
        answer[offset(GAPS[gaps[k]], 1)] = [LOOSE[left[k]], u]
        answer[offset(GAPS[gaps[k]], 2)] = [LOOSE[right[k]], v]
    if audit:
        # Different assignments and orientation-only changes exhaust alternatives.
        rules.append(LinearConstraint(np.isin(np.arange(m), selected).astype(float), ub=17))
        alt, second_best = choose()
        delta = np.diff(np.sort(choices[:, selected], axis=0)[:2], axis=0).ravel()
        return answer, dict(cost=optimum, next_assignment=second_best,
                            assignment_gap=second_best-optimum,
                            changed_gaps=[GAPS[gaps[k]] for k in alt if k not in selected],
                            orientation_gap=float(delta.min()),
                            closest_orientation=GAPS[gaps[selected[delta.argmin()]]])
    return answer


if __name__ == "__main__":
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    x, y = channels(read_images(workspace))
    result = optimize((x + y) / 2)
    (workspace / "answer.json").write_text(json.dumps(result) + "\n", encoding="utf-8")
