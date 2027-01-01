"""Additional directional check using ten recordings outside the task.

Requires the same snapshot as verify.py. The controls are used only in
this post hoc analysis. No control, learned weights or labels are supplied
to the solver. The target correspondence is kept fixed for this test.
"""

import argparse
from pathlib import Path
import sys
import numpy as np

from verify import crop, read, sampling, sha

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import assignment, inputs, read_video, standardize
from video import observed


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("snapshot", type=Path)
    root = ap.parse_args().snapshot
    meta = read("authoring/sources.json")
    source = root / "dataset/manifest.json"
    assert sha(source) == meta["manifest_sha256"]
    manifest = read(source)
    names = {x["capture"] for x in meta["takes"]}
    controls = meta["controls"]
    other = {t["capture"] for t in controls}
    assert names.isdisjoint(other) and len(other) == len(controls) == 10
    imgs = []
    tokens = []
    for record in controls:
        item = manifest["captures"][record["source"]]
        assert item["capture_id"] == record["capture"]
        art = {a["role"]: a for a in item["artifacts"]}
        files = {}
        for name in ["ble_session", "video"]:
            files[name] = root / art[name]["path"]
            assert sha(files[name]) == art[name]["sha256"]
            assert art[name]["public_license"] == "CC-BY-SA-4.0"
        moves = read(files["ble_session"])["moves"]
        times = np.array([t["t_ms"] for t in moves]) * 0.001
        idx, _, _ = sampling(times, 50, art["video"]["media"], record["offset"])
        masked = crop(files["video"], idx, record["pixel_sha"])
        imgs.extend([observed(v) for v in masked])
        tokens.append([t["move"] for t in moves])
    train, design = inputs(np.stack(imgs), tokens)
    logs = read("environment/assets/recorder.json")["logs"]
    x, r = inputs(read_video("environment/assets/input.mp4", 2 * len(logs)), logs)
    rows = read("tests/gt.json")["states"]
    y = np.zeros(len(rows), int)
    for j, (i, b, *_) in enumerate(rows):
        y[2 * (i - 1) + abs(b) - 1] = 2 * j + int(b < 0)
    targets = np.stack([x, x[:, ::-1]], 1).reshape(2 * len(y), -1)
    for description, mask in [
        ("all", np.ones(len(train), bool)),
        ("six-record subset", np.repeat([t["subset"] for t in controls], 2)),
    ]:
        a = design[mask].reshape(-1, r.shape[-1])
        b = train[mask].reshape(-1, x.shape[-1])
        for reg in [0.12, 0.3, 0.7]:
            w = np.linalg.solve(a.T @ a + reg * len(a) * np.eye(a.shape[1]), a.T @ b)
            p = standardize(r @ w, 0.03).reshape(len(y), -1)
            s = p @ targets.T / p.shape[-1]
            delta = s[np.arange(len(y)), y] - s[np.arange(len(y)), y ^ 1]
            print(
                description,
                reg,
                "correct signed assignments",
                int((assignment(s) == y).sum()),
                "correct directions with pairs fixed",
                int((delta > 0).sum()),
                "clip 23 margin",
                round(float(delta[np.flatnonzero(y // 2 == 22)[0]]), 6),
            )


if __name__ == "__main__":
    main()
