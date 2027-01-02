"""Recalculate the ranking from the published LFR Matlab archive."""

import numpy as np
import csv, itertools, sys, json
from scipy.io import loadmat
from pathlib import Path


def check(file, folder):
    observed = loadmat(file, squeeze_me=True)["trackData"]
    tracks = [
        {int(x[3]): x[:2] - 1 for x in frame if np.isfinite(x[3])}
        for frame in observed[:341]
    ]
    labels = json.loads((folder / "authoring/gates.json").read_text())
    with (folder / "environment/assets/gates.csv").open() as f:
        gates = {
            l: np.array(list(map(int, row))).reshape(-1, 3)
            for l, *row in list(csv.reader(f))[1:]
        }
    for l, p in gates.items():
        for n, x, y in p:
            assert np.max(np.abs(tracks[n][labels[l][0]] - [x, y])) <= 0.500001
        for row, target in zip(p[1:-1], (816, 612, 408, 204)):
            assert int(row[0]) == min(
                range(int(p[0, 0]), int(p[-1, 0]) + 1),
                key=lambda n: abs(tracks[n][labels[l][0]][0] - target),
            )
    lengths = []
    for l, m in itertools.combinations(sorted(gates), 2):
        a, b = labels[l][0], labels[m][0]
        start = max(gates[l][0, 0], gates[m][0, 0])
        end = min(gates[l][-1, 0], gates[m][-1, 0])
        z = [np.linalg.norm(t[a] - t[b]) for t in tracks[start : end + 1]]
        lengths.append((l + m, int(start), np.asarray(z)))

    def rank(r):
        rows = []
        for pair, n, d in lengths:
            spans = np.flatnonzero(np.diff(np.r_[False, d <= r, False])).reshape(-1, 2)
            vals = [(int(b - a), int(n + a)) for a, b in spans]
            count, frame = max(vals, default=(0, None))
            x = None
            if count:
                x = round(
                    float(
                        np.mean(
                            [
                                tracks[k][labels[l][0]][0]
                                for k in range(frame, frame + count)
                                for l in pair
                            ]
                        )
                    ),
                    3,
                )
            rows.append(dict(pair=pair, count=count, start=frame, x=x))
        return sorted(rows, key=lambda a: -a["count"])

    return {str(k): rank(k) for k in range(8, 13)}


if __name__ == "__main__":
    obj = check(sys.argv[1], Path(__file__).resolve().parents[1])
    print(json.dumps(obj, indent=2))
