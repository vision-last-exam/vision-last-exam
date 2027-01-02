from pathlib import Path
import sys, json
import numpy as np
import cv2
from scipy.ndimage import gaussian_filter1d

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import recover as r

sys.path.insert(0, str(root / "tests"))
import evaluate

gt = json.loads((root / "tests/gt.json").read_text())
ws = root / "environment/assets"
x = r.load(ws)
ix = np.array([int(c == "b") for c in gt["fast_files"]])
print("File sizes", len(set(p.stat().st_size for p in ws.iterdir())))


def score(v):
    a, b = [v[np.arange(17) + 17 * (ix ^ k)] for k in (0, 1)]
    result = evaluate.grade(
        dict(
            fast_files=gt["fast_files"],
            fast=np.clip(a, 0, 3).tolist(),
            slow=np.clip(b, 0, 3).tolist(),
        ),
        gt,
    )
    return (
        result["reward"],
        [round(result[j + "_mae"], 4) for j in ["fast", "slow"]],
        [round(result[j + "_rmse"], 4) for j in ["fast", "slow"]],
    )


print(
    "Both reference medians supplied",
    score(
        np.where(
            np.repeat([0, 1], 17) == np.tile(ix, 2),
            np.median(gt["fast"]),
            np.median(gt["slow"]),
        )
    ),
)
for feature in [
    x.mean((1, 2, 3)),
    x.std((1, 2, 3)),
    np.mean(abs(np.diff(x.astype(float), axis=1)), axis=(1, 2, 3)),
]:
    m = np.sum((feature[:17] < feature[17:]) == ix)
    print("Simple feature better sign", max(m, 17 - m), "of 17")
# Grant exact survey membership to all speed-only baselines.
for lag in [1, 2, 4, 8]:
    for win in [9, 19, 31]:
        est = []
        for a in x:
            delta = [
                cv2.calcOpticalFlowFarneback(
                    a[k], a[k + lag], None, 0.5, 3, win, 3, 5, 1.2, 0
                )
                for k in range(0, 288 - lag, 10)
            ]
            est.append(
                np.linalg.norm(
                    np.median(np.stack(delta)[:, 8:-8, 8:-8], axis=(0, 1, 2))
                )
                * 0.9
                / lag
            )
        print("Farneback", lag, win, score(np.array(est)), flush=True)
    for hann in [False, True]:
        win = cv2.createHanningWindow((56, 56), cv2.CV_32F) if hann else None
        est = []
        for a in x:
            motion = [
                cv2.phaseCorrelate(a[k].astype("f"), a[k + lag].astype("f"), win)[0]
                for k in range(0, 288 - lag, 6)
            ]
            est.append(np.linalg.norm(np.median(motion, axis=0)) * 0.9 / lag)
        print("Phase", lag, hann, score(np.array(est)), flush=True)
s = np.stack([r.scan(a)[1] for a in x])
for branch in range(4):
    v = (np.argmax(s[:, branch], 1) - 75) * 0.02
    print("Single ridge", branch, score(abs(v)))
for pen in (10, 15, 20, 25, 30, 50, 75):
    v = np.zeros(34)
    for j in [0, 1]:
        ids = np.arange(17) + 17 * (ix ^ j)
        v[ids] = r.profile(pen, s[ids])
    print("Two ridges with spatial prior", pen, score(v))
