"""Try simple label, size and geometry orderings without reading any JPEG."""

import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def proposals(assets):
    doc = json.loads((assets / "records.json").read_text())
    d = np.asarray(doc["differences"])
    x, y = np.moveaxis(np.asarray(doc["calibration"]), 2, 0)
    z = x + 1j * y
    z = (z - z[:, 1:2]) * 480 / (z[:, 9:10] - z[:, 1:2])
    spread = np.maximum(z.std(0), 1)
    mid = np.asarray(doc["midpoints"])
    probe = mid[..., 0] + 1j * mid[..., 1]
    rankers = [
        np.linalg.norm(probe, axis=1),
        np.linalg.norm((probe - z.mean(0)) / spread, axis=1),
        *(column for column in mid.reshape(len(mid), -1).T if np.ptp(column) > 0),
        np.arange(len(d)),
        d.sum(1),
        np.linalg.norm(d, axis=1),
        np.linalg.norm(d / spread, axis=1),
        *(column for column in d.T if np.ptp(column) > 0),
    ]
    photos = np.arange(1, 181)
    sizes = [(assets / f"w{i:03d}.jpg").stat().st_size for i in photos]
    for label, order in [
        ("suffix", photos),
        ("bytes", photos[np.argsort(sizes, kind="stable")]),
    ]:
        for pairs in (
            order.reshape(90, 2),
            order.reshape(2, 90).T,
            np.column_stack((order[:90], order[90:][::-1])),
        ):
            for values in rankers:
                rank = values.argsort(kind="stable")
                for index in (rank, rank[::-1]):
                    proposal = np.empty_like(pairs)
                    proposal[index] = pairs
                    yield label, np.sort(proposal, axis=1)


if __name__ == "__main__":
    trials = list(proposals(ROOT / "environment/assets"))
    key = np.sort(json.loads((ROOT / "tests/gt.json").read_text())["pairs"], axis=1)
    valid = set(map(tuple, key))
    for grouping in ("suffix", "bytes"):
        group = [p for label, p in trials if label == grouping]
        scores = [np.all(p == key, axis=1).sum() for p in group]
        intact = [sum(tuple(row) in valid for row in p) for p in group]
        print(
            grouping,
            len(group),
            "attempts, best exact",
            max(scores),
            "most intact",
            max(intact),
        )
