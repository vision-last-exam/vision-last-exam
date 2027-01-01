"""Direction evidence at the signed assignment inferred from the challenge.

When estimating a motion response for log i, its two clips are always
excluded from the ridge fit. Keep the clip-to-log assignment fixed.
"""

import itertools
from pathlib import Path
import json
import numpy as np
from stability import inputs, fit, initial, read_video, signed, held, certify


def main():
    path = Path("environment/assets")
    logs = json.loads((path / "recorder.json").read_text())["logs"]
    x, r = inputs(read_video(path / "input.mp4", 2 * len(logs)), logs)
    y = fit(x, r, initial(x, logs))
    a = held(x, r, y, 0.30)
    _, gap = certify(a, y)
    delta = a[np.arange(len(y)), y] - a[np.arange(len(y)), y ^ 1]
    print(
        "minimum assigned direction margin",
        round(float(delta.min()), 6),
        "assignment gap",
        round(gap, 6),
    )
    chrono = np.stack([x[abs(k) - 1, :: int(np.sign(k))] for k in signed(y)])
    # Accumulate sufficient statistics for each complete solve.
    seq = np.arange(len(y)) // 2
    design = r.reshape(len(logs), -1, r.shape[-1])
    motions = chrono.reshape(len(logs), -1, x.shape[-1])
    cross = design.transpose(0, 2, 1) @ motions
    gram = design.transpose(0, 2, 1) @ design
    wrong = set()
    for trial in sorted(Path("authoring/frontier").glob("trial-*")):
        rows = json.loads((trial / "answer.json").read_text())["states"]
        for j, (_, code, *_) in enumerate(rows):
            i = int(np.flatnonzero(y // 2 == j)[0])
            if (code < 0) != bool(y[i] % 2):
                wrong.add(j)
    for clip in sorted(wrong):
        i = int(np.flatnonzero(y // 2 == clip)[0])
        print(
            "clip",
            clip + 1,
            "forward and reverse",
            np.round(a[i, 2 * clip : 2 * clip + 2], 6),
            "local rank",
            int((a[i] > a[i, y[i]]).sum() + 1),
        )
        rest = np.flatnonzero(np.arange(len(logs)) != seq[i])
        for count in range(4):
            margins = []
            for omit in itertools.combinations(rest, count):
                keep = np.setdiff1d(rest, omit)
                w = np.linalg.solve(
                    gram[keep].sum(0)
                    + 0.30 * len(keep) * design.shape[1] * np.eye(r.shape[-1]),
                    cross[keep].sum(0),
                )
                p = r[i] @ w
                p -= p.mean(0)
                p /= p.std(0) + 0.03
                margins.append(np.mean(p * (chrono[i] - chrono[i, ::-1])))
            print(
                "other solves omitted",
                count,
                "same direction",
                int(np.sum(np.array(margins) > 0)),
                "of",
                len(margins),
                "minimum",
                round(float(min(margins)), 6),
            )


if __name__ == "__main__":
    main()
