"""Retrospective seed sensitivity on the published scoring grid. Uses the key."""
import importlib.util
import json
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def grid(rows):
    return np.array([list(r) for r in rows], dtype=np.uint8)


def radius_fit(distance, region, eligible, gold, count):
    """Include tied distances together. -1 selects an empty disk."""
    total = int((gold == 5).sum())
    options = []
    for i in range(count):
        use = eligible & (gold != 0) & (region == i)
        radii, group = np.unique(distance[use], return_inverse=True)
        quartz = gold[use] == 5
        tp = np.r_[0, np.bincount(group[quartz], minlength=len(radii)).cumsum()]
        fp = np.r_[0, np.bincount(group[~quartz], minlength=len(radii)).cumsum()]
        options.append((np.r_[-1, radii], tp, fp))

    # At ratio n/d, maximize d*TP - n*FP over independent regional choices.
    # The first maximum chooses the smallest cutoff in a tie.
    n, d = 0, total
    while True:
        cuts, hits, extra = [], 0, 0
        for radii, tp, fp in options:
            j = np.argmax(d * tp - n * fp)
            cuts.append(int(radii[j]))
            hits += int(tp[j])
            extra += int(fp[j])
        gap = d * hits - n * (total + extra)
        if gap == 0:
            break
        if gap < 0:
            raise ValueError("Ratio decreased")
        n, d = hits, total + extra

    # Check the exact upper bound and reconstruct the mask on the full grid.
    best = sum(int(((total + extra) * t - hits * f).max()) for _, t, f in options)
    mask = eligible & (distance <= np.array(cuts)[region])
    if (best != hits * total or int((mask & (gold == 5)).sum()) != hits
            or int((mask & (gold != 0) & (gold != 5)).sum()) != extra):
        raise ValueError("Optimality or mask reconstruction failed")
    return mask, dict(tp=hits, fp=extra, quartz_iou=round(hits / (total + extra), 6),
                      squared_radii_px=cuts)


def replay():
    spec = importlib.util.spec_from_file_location("judge", ROOT / "tests/judge.py")
    judge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(judge)
    key = json.loads((ROOT / "tests/gt.json").read_text())
    trial = json.loads((HERE.parent / "astra-xhigh/answer.json").read_text())

    def score(answer):
        values = judge.scores(answer, key)
        return {"pass": judge.judge(answer, key), **{
            field: dict(iou=[round(v, 6) for v in row], mean=round(sum(row) / len(row), 6))
            for field, row in values.items()}}

    gold, answer = grid(key["B"]), grid(trial["B"])
    seeds = cv2.imread(str(ROOT / "environment/assets/B_seeds.png"), cv2.IMREAD_GRAYSCALE)
    _, _, stats, centres = cv2.connectedComponentsWithStats((seeds == 5).astype(np.uint8))
    if len(centres) != 13 or not np.all(stats[1:, cv2.CC_STAT_AREA] == 25):
        raise ValueError("Unexpected quartz seeds")
    centres = centres[1:].astype(np.int64)
    centres = centres[np.lexsort((centres[:, 0], centres[:, 1]))]
    y, x = np.indices(gold.shape) * 4 + 2
    squared = ((x[..., None] - centres[:, 0]) ** 2 + (y[..., None] - centres[:, 1]) ** 2)
    nearest, distance = squared.argmin(axis=2), squared.min(axis=2)
    result = dict(archived=score(trial), seed_centres_xy=centres.tolist(),
                  quartz_reference=int((gold == 5).sum()),
                  archived_quartz_by_true_phase={str(k): int(((answer == 5) & (gold == k)).sum())
                                                  for k in (4, 5, 8)})
    for name, separate, reserve in [
        ("shared_keep_8", False, True),
        ("regional_seeds_only", True, False),
        ("regional_keep_8", True, True),
    ]:
        eligible = answer != 8 if reserve else np.ones_like(answer, dtype=bool)
        region = nearest if separate else np.zeros_like(nearest)
        mask, result[name] = radius_fit(distance, region, eligible, gold,
                                        len(centres) if separate else 1)
        if reserve:
            prediction = np.where(eligible, np.where(mask, 5, 4), 8)
            result[name]["reconstructed"] = score(
                {"A": trial["A"], "B": ["".join(map(str, row)) for row in prediction]})
    return result


if __name__ == "__main__":
    report = replay()
    print(json.dumps(report, indent=2))
    if report != json.loads((HERE / "expected.json").read_text()):
        raise SystemExit("Replay differs from expected.json")
