"""Rebuild survey rectangles from the three KITTI training text files.

Run python authoring/rebuild.py /path/to/training. No pixels or oracle marks
are used to compute the reference. Input directories are calib, label_02
and oxts, each containing 0011.txt.
"""

from pathlib import Path
import json
import sys

import numpy as np
from scipy.spatial.transform import Rotation


def survey(training, subset="all"):
    cal = [
        np.fromstring(line.split(" ", 1)[1], sep=" ")
        for line in (training / "calib/0011.txt").read_text().splitlines()
    ]
    C = np.eye(4)
    C[:3, :3] = cal[4].reshape(3, 3)
    for row in cal[5:7]:
        C = C @ np.vstack((row.reshape(3, 4), [0, 0, 0, 1]))
    nav = np.loadtxt(training / "oxts/0011.txt")
    pose = np.tile(np.eye(4), (len(nav), 1, 1))
    pose[:, :3, :3] = Rotation.from_euler("xyz", nav[:, 3:6]).as_matrix()
    pose[:, :3, 3] = np.c_[
        (nav[:, 1] - nav[0, 1]) * np.cos(np.deg2rad(nav[0, 0])) * 111319.491,
        (nav[:, 0] - nav[0, 0]) * 111319.491,
        nav[:, 2] - nav[0, 2],
    ]
    pose = pose @ np.linalg.inv(C)
    pose = np.linalg.inv(pose[124]) @ pose
    rows = [
        s.split() for s in (training / "label_02/0011.txt").read_text().splitlines()
    ]
    boxes = []
    for key in [*range(12, 20), *range(22, 28)]:
        samples = []
        indices = []
        for r in rows:
            if (
                int(r[1]) != key
                or r[2] not in ("Car", "Van", "Truck")
                or not 5 < float(r[15]) < 23
            ):
                continue
            indices.append(int(r[0]))
            transform = pose[int(r[0])]
            x, y, z, a = map(float, r[13:17])
            point = transform @ np.array([x, y, z, 1])
            direction = transform[:3, :3] @ np.array([np.cos(a), 0, -np.sin(a)])
            samples.append(
                [
                    point[0],
                    point[2],
                    np.arctan2(direction[2], direction[0]),
                    float(r[12]),
                    float(r[11]),
                ]
            )
        values = np.array(samples)
        if subset == "all":
            print(
                key, len(samples), "centre SD (m)", values[:, :2].std(axis=0).round(3)
            )
        elif subset in ("even", "odd"):
            values = values[np.array(indices) % 2 == (subset == "odd")]
        elif subset in ("first", "second"):
            values = np.array_split(values, 2)[int(subset == "second")]
        boxes.append(np.median(values, axis=0))
    x, z, a, l, w = np.array(boxes).T
    corners = np.stack(
        [
            x + 1j * z + (i * l + 1j * j * w) / 2 * np.exp(1j * a)
            for i in (1, -1)
            for j in (1, -1)
        ],
        axis=1,
    )
    scale = np.linalg.norm(pose[204, :3, 3] - pose[110, :3, 3])
    frames = pose[110:205:2, :3].copy()
    frames[:, :, 3] /= scale
    P = np.array(cal[2:4]).reshape(2, 3, 4)
    P[:, :2] -= np.array([680, 100])[None, :, None] * P[:, 2:]
    rig = dict(
        projections=P.tolist(),
        poses=frames.round(8).tolist(),
        footprints=dict(zip("ABCDEFGHIJKLMN", np.c_[l, w].tolist())),
    )
    return np.stack([corners.real, corners.imag], -1).round(3).tolist(), rig, scale


if __name__ == "__main__":
    corners, rig, scale = survey(Path(sys.argv[1]))
    root = Path(__file__).resolve().parents[1]
    assert corners == json.loads((root / "tests/gt.json").read_text())
    assert rig == json.loads((root / "environment/assets/rig.json").read_text())
    print("Survey and rig reproduced. Scale (m)", scale)

    # Sensitivity check. The actual verifier always uses the full survey.
    import runpy

    verifier = runpy.run_path(str(root / "tests/evaluate.py"))
    for key in ("even", "odd", "first", "second"):
        alternative, _, _ = survey(Path(sys.argv[1]), key)
        results = sorted(
            [(float(max(w)), s) for s, _, _, w in verifier["openings"](alternative)],
            reverse=True,
        )
        print(key, results[:2])
        for source in sorted((root / "authoring/pilot").glob("?.json")):
            print(
                source.stem,
                verifier["evaluate"](json.loads(source.read_text()), alternative),
            )
