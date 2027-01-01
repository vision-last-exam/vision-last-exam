"""Check legal signed interval maps and localize discrepancies in final answers."""

import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from video import table


def validate(t, logs):
    n = len(logs)
    assert type(t) is dict and set(t) == {"states"}
    rows = t["states"]
    assert type(rows) is list and len(rows) == 2 * n
    assert all(
        type(r) is list and len(r) == 5 and all(type(x) is int for x in r) for r in rows
    )
    assert all(1 <= x <= 6 for r in rows for x in r[2:])
    assert sorted((r[0], abs(r[1])) for r in rows) == [
        (i + 1, k) for i in range(n) for k in (1, 2)
    ]
    link = [0] * (2 * n)
    for j, (i, b, *_) in enumerate(rows, 1):
        link[2 * (i - 1) + abs(b) - 1] = j if b > 0 else -j
    return np.array(rows), np.array(table(logs, link)["states"])


def main():
    logs = json.loads(Path("environment/assets/recorder.json").read_text())["logs"]
    truth, physical = validate(json.loads(Path("tests/gt.json").read_text()), logs)
    assert np.array_equal(truth, physical)
    for trial in sorted(Path("authoring/frontier").glob("trial-*")):
        pred, conditional = validate(
            json.loads((trial / "answer.json").read_text()), logs
        )
        a = truth[:, :2]
        b = pred[:, :2]
        agree = (a == b).all(1)
        which = (abs(a) == abs(b)).all(1)
        print(
            trial.name,
            "valid table, log and interval",
            int(which.sum()),
            "signed",
            int(agree.sum()),
            "conditional replay",
            int((conditional == pred).all(1).sum()),
            "integers",
            int((pred == truth).sum()),
            "of",
            truth.size,
        )
        for j in np.flatnonzero((pred != truth).any(1)):
            print(
                "clip",
                j + 1,
                "reference",
                truth[j].tolist(),
                "returned",
                pred[j].tolist(),
                "replay given returned link",
                conditional[j].tolist(),
            )


if __name__ == "__main__":
    main()
