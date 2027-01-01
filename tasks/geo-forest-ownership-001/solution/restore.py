"""Propagate sparse expert landmarks through the public stand geometry."""

import json
import os
from pathlib import Path

import cv2
import numpy as np
from scipy.spatial import cKDTree


def occupied(folder):
    for z in range(381):
        im = cv2.imread(str(folder / f"layer{z:03d}.png"), cv2.IMREAD_UNCHANGED)
        y, x = np.nonzero(im[512:])
        yield np.column_stack((x, y, np.full_like(x, z)))


def propagate(points, anchors):
    tree = cKDTree(anchors[:, :3])
    labels = []
    for xyz in points:
        idx = tree.query(xyz)[1]
        labels.append(anchors[idx, 3].astype("u1"))
    return np.concatenate(labels)


def main():
    wd = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    anchors = np.loadtxt(Path(__file__).with_name("landmarks.tsv"), dtype=int)
    labels = propagate(occupied(wd), anchors)
    (wd / "answer.json").write_text(
        json.dumps({"labels": labels.tobytes().hex()}) + "\n"
    )


if __name__ == "__main__":
    main()
