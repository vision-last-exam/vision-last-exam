import sys, json, io
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from itertools import permutations

folder = Path(sys.argv[1])
root = folder.parent
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import solve, sequence, response, depth, thickness

meas = json.loads(
    (
        root
        / (
            "measure.json"
            if (root / "measure.json").is_file()
            else "authoring/measure.json"
        )
    ).read_text()
)
gt = json.loads(
    (
        root / ("gt.json" if (root / "gt.json").is_file() else "tests/gt.json")
    ).read_text()
)
ref = gt["order"]


def control():
    rows = {}
    for path in sorted(folder.glob("?.png")):
        a = depth(path)
        lo, hi = np.hsplit(a, 2)
        h = hi - lo
        top = h[:110]
        edge = np.argmax(np.isfinite(h[:, 85:-85]), axis=0)
        rough = a - gaussian_filter(a, 1.4)
        rows[path.stem] = [
            path.stat().st_size,
            np.isfinite(h).sum(),
            np.nanmean(h),
            np.nansum(h),
            np.nansum(top),
            np.nanmax(top),
            np.nanmedian(h),
            np.nanstd(h),
            np.nanmedian(abs(rough)),
            np.nanstd(rough),
            edge.mean(),
            edge.std(),
            np.abs(np.diff(edge)).mean(),
        ]
    for j, label in enumerate(
        "bytes outline mean total top topmax median sd rough rms tip scatter step".split()
    ):
        for sign in (1, -1):
            seq = "".join(sorted(rows, key=lambda s: sign * rows[s][j]))[:4]
            print("sort", label, sign, seq, sum(a == b for a, b in zip(seq, ref)))
    # Treat every file frame as though it were the reference.
    field = {q["asset"]: depth(folder / (q["asset"] + ".png")) for q in meas}
    tab = {
        k: np.array(
            [
                np.nansum(g) * 0.01
                for g in np.hsplit(
                    np.diff(np.stack(np.hsplit(a, 2)), axis=0)[0][:110, 80:520], 2
                )
            ]
        )
        for k, a in field.items()
    }
    order = "".join(q["asset"] for q in meas[1:])
    print(
        "source order without registration, L1",
        round(error(response(order, tab, tab["start"])), 3),
    )


def error(ans):
    return float(abs(np.array(ans["loss"]) - gt["loss"]).sum())


def report():
    control()
    for j, params in enumerate(
        [
            (21, 33, 7200, 12),
            (25, 32, 22000, 10),
            (18, 32, 4800, 10),
            (24, 34, 8700, 12),
            (20, 30, 15100, 10),
            (27, 34, 12200, 10),
        ]
    ):
        fields, res = solve(folder, *params)
        for tol in [0.2, 0.35, 0.5]:
            seq = sequence(fields, tol)
            ans = response(seq, res, res["start"])
            d = fields[ref[1]] - fields[ref[2]]
            print(
                "test",
                j,
                tol,
                seq[:4],
                round(error(ans), 3),
                "spall",
                round((d > tol).sum() / params[-1] ** 2, 3),
                "reverse",
                round((d < -tol).sum() / params[-1] ** 2, 3),
                flush=True,
            )
        if j == 0:
            # Every inversion carries a directed penalty for thick material magically reappearing.
            keys = list(sorted(res))
            keys.remove("start")
            pen = np.array(
                [
                    [np.count_nonzero(fields[b] - fields[a] > 0.35) for b in keys]
                    for a in keys
                ]
            )
            ranks = []
            for ix in permutations(range(9), 4):
                left = set(range(9))
                s = 0
                for ii in ix:
                    left.remove(ii)
                    s += sum(pen[ii, k] for k in left)
                ranks.append((int(s), "".join(keys[q] for q in ix)))
            print("first six of", len(ranks), sorted(ranks)[:6])
    # Shift each registered exposure by one half-pixel, without fitting again.
    trial = {}
    for dx, dz in [(0, 0), (0.05, 0), (-0.05, 0), (0, 0.05), (0, -0.05)]:
        cols = []
        for q in meas:
            a = depth(folder / (q["asset"] + ".png"))
            t = np.array(q["x"]) + np.array([dx, 0.0, dz]) * (q["stage"] > 0)
            h = thickness(a, np.array(q["r"]), t, scale=12)
            cols.append([v.sum() / 144 for v in np.hsplit(h, 2)])
        trial[dx, dz] = np.array(cols)
    f = np.stack(list(trial.values()))
    rand = np.random.default_rng(56002).integers(0, len(f), (10000, 10))
    tab = f[rand, np.arange(10)]
    stages = np.concatenate(
        (tab[:, :5], np.median(tab[:, 5:], axis=1)[:, None, :]), axis=1
    )
    errors = abs(-np.diff(stages, axis=1) - gt["loss"]).sum((1, 2))
    print("shift test", np.round(np.percentile(errors, [0, 50, 95, 99, 100]), 3))
    print(
        "max difference per stage from shifts",
        np.round(np.ptp(f, axis=0).max(axis=1), 3),
    )
    print(
        "calibration", np.round(np.array([m["v32"] for m in meas]) - f[0], 3).tolist()
    )


if __name__ == "__main__":
    report()
