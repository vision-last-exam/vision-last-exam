"""Partial information baselines. Only the final comparison uses grading labels."""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.distance import cdist

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import recover

ws = root / "environment/assets"
z, order = recover.recover(ws)
films = np.stack(
    [np.asarray(Image.open(ws / f"line{i:03}.png"), int) for i in range(384)]
)
depth = (256 - films // 255).sum(1)
print(
    "as-stored lines with an admissible seam at column zero",
    sum(recover.decode(d) is not None for d in depth),
)
print("distance to source counts", int(np.max(z) - np.min(z)))
# Grant the correctly oriented unrolled survey signals and their family, but
# no mutual ordering. To measure gain as well, grant the complete absolute profiles
# after ordering. Neither privilege is available to the tested agents.
top = np.stack([recover.encode(row) for row in z])
assert all(
    any(
        np.array_equal(np.roll(depth[k], i), s)
        or np.array_equal(np.roll(depth[k][::-1], i), s)
        for i in range(192)
    )
    for k, s in zip(order[:192], top)
)
rng = np.random.default_rng(734)
idx = rng.permutation(192)
truth = json.loads((root / "tests/gt.json").read_text())
with tempfile.TemporaryDirectory() as folder:
    exe = Path(folder) / "check"
    subprocess.run(
        [
            "c++",
            "-O3",
            "-std=c++17",
            str(Path(__file__).with_name("ground.cpp")),
            "-o",
            exe,
        ],
        check=True,
    )
    scores = []
    for kind, field in [
        ("signal", top),
        ("log signal", np.log1p(top)),
        ("derivative", np.diff(top, axis=1)),
        ("height oracle", z - z.max(axis=1, keepdims=True)),
    ]:
        for sigma in (0, 1, 3):
            for normalize in (False, True):
                a = field[idx].astype(float)
                if sigma:
                    a = gaussian_filter1d(a, sigma, axis=1)
                if normalize:
                    a = (a - a.mean(1, keepdims=True)) / a.std(1, keepdims=True)
                d = cdist(a, a)
                path = [int(np.where(idx == 0)[0][0])]
                for _ in range(191):
                    j = path[-1]
                    d[:, j] = np.inf
                    path.append(int(d[j].argmin()))
                perm = idx[path]
                guess = z[perm]
                raw = "192\n" + " ".join(map(str, guess.ravel())) + "\n"
                data = np.fromstring(
                    subprocess.run(
                        [exe], input=raw, capture_output=True, text=True, check=True
                    ).stdout,
                    sep=" ",
                    dtype=int,
                ).reshape(-1, 3)
                gain = data[:, 2].max()
                predicted = dict(
                    sites=data[data[:, 2] == gain, :2].tolist(), gain=int(gain)
                )
                scores.append(int(predicted == truth))
                print(
                    kind,
                    sigma,
                    normalize,
                    "correct rows",
                    int(np.sum(perm == np.arange(192))),
                    "reward",
                    scores[-1],
                )
print(
    "Signal-only attempts given unroll and height evaluation", sum(scores[:18]), "/18"
)
print("Extra tests also given all true height profiles", sum(scores[18:]), "/6")
