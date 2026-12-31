"""Uniform coordinate readout sensitivity, plus distinct geometric assumptions."""

import sys
import csv
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from recover import solve, dates, groundA, groundB, feetB, headsA, headsB, shadowsB

n = int(sys.argv[1]) if len(sys.argv) > 1 else 500
rng = np.random.default_rng(254)


def noisy(x, w):
    return np.array(x) + rng.uniform(-1, 1, np.shape(x)) * w


def draw(scale, pp=False):
    fb = noisy(feetB, scale)
    gb = noisy(groundB, scale)
    gb[:2] = fb[:2]
    ca = noisy([720, 480], [14, 10]) if pp else (720, 480)
    cb = noisy([1408, 792], [70, 40]) if pp else (1408, 792)
    return solve(
        noisy(groundA, scale),
        gb,
        noisy(headsA, scale),
        fb,
        noisy(headsB, scale),
        noisy(shadowsB, scale),
        ca,
        cb,
    )


def summary(label, m):
    print(label)
    for level, row in zip(
        [5, 50, 95], np.percentile(m, [5, 50, 95], axis=0, method="nearest")
    ):
        print(
            "P%02d" % level,
            "spring/autumn",
            dates(row[2:6]),
            "az,el",
            np.round(row[:2], 2),
            "A el residual",
            round(row[6], 2),
            "fA,fB",
            np.round(row[7:], 1),
        )


def priors():
    yield "nominal", {}
    for w in (0, 10, 25, 100, 200):
        yield "spacing_" + str(w), {"spacing": w}
    for f in (800, 960, 1100, 1300, 1450):
        yield "fA_" + str(f), {"a_focal": f}
    for f in (3500, 4500, 6500, 8000):
        yield "fB_" + str(f), {"b_focal": f}
    for t in (-1, -0.5, 0.5, 1):
        yield "rollB_" + str(t), {"tilt": t}
    for x, y in ((1268, 792), (1548, 792), (1408, 712), (1408, 872)):
        yield "Bcenter_" + str((x, y)), {"cb": (x, y)}
    for x, y in ((684, 480), (756, 480), (720, 456), (720, 504)):
        yield "Acenter_" + str((x, y)), {"ca": (x, y)}
    for k in range(len(groundA)):
        yield (
            "omit_ground_" + str(k + 1),
            {"ga": np.delete(groundA, k, axis=0), "gb": np.delete(groundB, k, axis=0)},
        )


columns = [
    "test",
    "trial",
    "az",
    "el",
    "spring_doy",
    "spring_min",
    "autumn_doy",
    "autumn_min",
    "A_el_residual",
    "fA",
    "fB",
]
with open("sensitivity.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(columns)
    for name, kwargs in priors():
        s = solve(**kwargs)
        w.writerow([name, 0, *s])
        print(
            name,
            dates(s[2:6]),
            np.round(s[:2], 2),
            "A el residual",
            round(s[6], 2),
            "fA,fB",
            np.round(s[7:], 1),
        )
    for scale, pp in [(1, False), (2, False), (0, True), (2, True)]:
        name = "uniform_±%dpx" % scale + ("_PP" if pp else "")
        vals = []
        for k in range(n):
            v = draw(scale, pp)
            w.writerow([name, k, *v])
            vals.append(v)
        summary(name, np.array(vals))
