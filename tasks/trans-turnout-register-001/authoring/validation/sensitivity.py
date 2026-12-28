"""Audit the 340 horizontal measurements with the data authors' spline family.
This is a retrospective sensitivity analysis and never affects the frozen score.
"""

from pathlib import Path
import sys

import numpy as np
from scipy.optimize import brentq

base = Path(__file__).resolve().parent
sys.path.insert(0, str(base))
import replay


def at_row(pts, y, alpha):
    p = np.array([[v["x"], v["y"]] for v in pts], float)
    if p[0, 1] > p[-1, 1]:
        p = p[::-1]
    assert p[0, 1] < y < p[-1, 1]
    # Labels4Rails pads both ends with an auxiliary point one row down.
    p = np.vstack((p[0] + [0, 1], p, p[-1] + [0, 1]))
    ind = int(np.flatnonzero((p[:-1, 1] <= y) & (p[1:, 1] > y))[0])
    assert 1 <= ind < len(p) - 2
    a, b, c, d = p[ind - 1 : ind + 3]
    if b[1] == y:
        return b[0]
    # Hermite form of the Catmull-Rom segment BC. No rounding until after inversion.
    u, v, w = np.linalg.norm([b - a, c - b, d - c], axis=1) ** alpha
    assert min(u, v, w) > 0
    mb = v * ((b - a) / u - (c - a) / (u + v) + (c - b) / v)
    mc = v * ((c - b) / v - (d - b) / (v + w) + (d - c) / w)

    def curve(t):
        return b + (c - b) * t * t * (3 - 2 * t) + t * (1 - t) * ((1 - t) * mb - t * mc)

    t = brentq(lambda t: curve(t)[1] - y, 0, 1)
    return float(curve(t)[0])


def audit():
    result = {}
    answer = replay.load(base.parent / "pilot" / "answer.json")
    truth = {k: r for g in replay.load(replay.GT) for k, r in g["surveys"].items()}
    records = replay.load(base / "records.json")
    sources = replay.load(base / "rail_points.json")
    pred = {k: r for g in answer for k, r in g["surveys"].items()}
    for k, r in records.items():
        src = sources[k]
        x0, y0 = r["crop_xyxy"][:2]
        routes = [r["ego"], r["alternate"]]
        if src["switch"]["direction"] == "right":
            routes.reverse()
        paths = [
            src["tracks"][v][n + " rail"]["points"]
            for v in routes
            for n in ["left", "right"]
        ]
        fs = [
            replay.curves(r, src, method)
            for method in [
                replay.PchipInterpolator,
                replay.linear,
                replay.steffen,
                replay.limited,
            ]
        ]
        for i, y in enumerate(r["rows"]):
            for j, path in enumerate(paths):
                out = dict(
                    reference=truth[k]["rails"][i][j], submitted=pred[k]["rails"][i][j]
                )
                for name, curves in zip(["pchip", "linear", "steffen", "limited"], fs):
                    out[name] = float(curves[j](y0 + y)) - x0
                for alpha, name in [
                    (0.5, "centripetal"),
                    (0, "uniform"),
                    (1, "chordal"),
                ]:
                    out[name] = at_row(path, y0 + y, alpha) - x0
                assert out["reference"] == round(out["pchip"])
                result[f"{k}/{y}/{['LL','LR','RL','RR'][j]}"] = out
    assert len(result) == 340
    for name in [
        "pchip",
        "linear",
        "steffen",
        "limited",
        "centripetal",
        "uniform",
        "chordal",
    ]:
        errs = [abs(round(o[name]) - o["submitted"]) for o in result.values()]
        misses = [k for k, e in zip(result, errs) if e > 8]
        if name in {"pchip", "centripetal"}:
            assert misses == ["F09.png/184/LR"]
        if name == "linear":
            assert not misses
        print(
            name,
            "passed",
            sum(int(e <= 8) for e in errs),
            "max",
            max(errs),
            "F09 row 184 LR",
            round(result["F09.png/184/LR"][name], 5),
            "misses",
            misses,
        )
    print(
        "PCHIP and centripetal Catmull-Rom max difference",
        max(abs(o["pchip"] - o["centripetal"]) for o in result.values()),
    )
    return result


if __name__ == "__main__":
    audit()
