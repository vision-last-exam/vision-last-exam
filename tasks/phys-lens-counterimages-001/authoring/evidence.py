"""Compare E-arc alternatives before consulting any catalog coordinates."""

from pathlib import Path
import json
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
import invert as solver


def evaluate():
    img = solver.read_image(ROOT / "environment/assets")
    w = solver.layer(img)
    cores = solver.nuclei(w)
    axis = solver.lens_axis(img, cores[1])
    ref = solver.bootstrap(w, cores, 0.37, None, 0.5)
    a, b = solver.main_images(w, cores, ref, 0.37, None)
    for view, ids in zip([a, b], solver.groups()):
        view[ids] = solver.SEEDS[ids]
    views = np.array([a, b])
    group, _ = solver.membership(views, cores, ref, axis, -1, 5, 1.0)
    rows, choices, cost, _ = solver.propose_arc(
        solver.layer(img, 1.2), views, ref, cores[1], axis, "E", group
    )
    # Three copies of exactly the same source in this call recover each
    # source's contribution before aggregation over the main images.
    individual = [
        solver.compare_patches(img, [v, v], v, rows, choices) for v in (a, b, ref)
    ]
    reg, corr = np.mean(individual, axis=0)
    combined = cost + reg - 11 * corr
    order = np.argsort(combined)
    assert np.allclose(
        [reg, corr], solver.compare_patches(img, views, ref, rows, choices)
    )
    variants = {"base": cost, "no_texture": cost + reg, "full": combined}
    for i, k in enumerate("ABC"):
        vals = np.mean([p for j, p in enumerate(individual) if i != j], axis=0)
        variants["omit_" + k + "_in_final_term"] = cost + vals[0] - 11 * vals[1]
    selected = {k: int(v.argmin()) for k, v in variants.items()}
    candidates = {}
    for i in sorted(set(selected.values()) | set(map(int, order[:3]))):
        candidates[str(i + 1)] = {
            "rank": int(np.where(order == i)[0][0] + 1),
            "base": round(float(cost[i]), 5),
            "geometry_penalty": round(float(reg[i]), 5),
            "texture_by_view": [round(float(c[i]), 5) for _, c in individual],
            "average_texture": round(float(corr[i]), 5),
            "loss": round(float(combined[i]), 5),
            "xy_by_id": dict(zip(map(str, rows + 1), choices[i].tolist())),
        }
    return {
        "candidate_count": len(choices),
        "chosen_by_method": {k: v + 1 for k, v in selected.items()},
        "hypotheses": candidates,
    }


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
