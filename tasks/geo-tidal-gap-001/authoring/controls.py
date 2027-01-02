"""Run from the task directory. Uses target only for the error summaries."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path("solution").resolve()))
from solve import *

x = movie(Path("environment/assets"))
truth = np.array(json.loads(Path("tests/gt.json").read_text())["offset"])


def err(q):
    return np.linalg.norm(q - truth)


def summary(k, q):
    e = np.array([err(z) for z in q])
    print(
        k,
        "passed",
        int(sum(e <= 0.45)),
        "of",
        len(e),
        "min median max",
        np.percentile(e, [0, 50, 100]).round(4),
    )


P = twospec(x, 224, 240).mean(0)
pitches = []
wd = []
for lo, hi in [(0.015, 0.08), (0.015, 0.12), (0.02, 0.16), (0.02, 0.20)]:
    wave, score = disperse(P, lo, hi)
    print("wave", lo, hi, wave.round(5), "fit", round(score, 4))
    pitches.append(wave[-1])
    wd.append(wave[:2])
del P
speeds = []
for h in [97, 98, 98.5, 99]:
    y = np.maximum(x.astype("float32") - np.percentile(x, h), 0)
    z = twospec(y, 112, 240)
    drift, score = fitpair(*z)
    speeds.append(drift)
    print("bright", h, "drift", drift.round(3), "score", round(score, 4))
    del y, z
f = tensor(x)
summary(
    "crossed bands and brightness",
    [recover(f, d, s)[0] for s in pitches for d in speeds],
)
print("default", recover(f, speeds[1], pitches[1]))
summary(
    "wrong vertical registration",
    [recover(f, d, s)[0] * [1, -1] for s in pitches for d in speeds],
)
summary("using wave drift for both", [recover(f, d, s)[0] for d, s in zip(wd, pitches)])
summary(
    "omit strip, grant the true vertical displacement",
    [np.array([224 * s, truth[1]]) for s in pitches],
)
D = []
for g in [0.5, 0.75, 1]:
    h = tensor(x, w=40, gamma=g) if g != 1 else f
    for k in (8, 12, 16, 20):
        t = h[0][:k], h[1][:k]
        D.append(recover(t, speeds[1], pitches[1])[0])
summary("edge normalization and width", D)
