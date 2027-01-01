"""Direct color and crop similarity baselines with the same inventory constraints."""

import csv
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist


def features(path):
    a = np.asarray(Image.open(path).convert("RGB").resize((96, 96)), float) / 255
    b = a[(a.mean(2) > 0.07) & (a.mean(2) < 0.93)]
    hist = np.hstack(
        [np.histogram(b[:, k], 16, (0, 1), density=True)[0] for k in range(3)]
    )
    luma = a.mean(2)
    shape = np.array(Image.fromarray(luma.astype("f")).resize((12, 12))).reshape(-1)
    return [hist, b.mean(0), b.std(0), shape]


d = Path(sys.argv[1])
labels = [
    v["object"]
    for v in csv.DictReader((d / "inventory.csv").open())
    for _ in range(int(v["fields"]))
]
ref = [p for p in sorted(d.iterdir()) if p.name[0] in labels]
ids = np.array([p.name[0] for p in ref])
q = list(map(features, sorted(d.glob("field*.webp"))))
r = list(map(features, ref))
for i, label in enumerate(["histogram", "mean", "spread", "luma"]):
    dist = cdist([s[i] for s in q], [s[i] for s in r])
    cost = np.stack([dist[:, ids == k].min(1) for k in labels], 1)
    result = "".join(labels[t] for t in linear_sum_assignment(cost)[1])
    gt = Path(sys.argv[2]) if len(sys.argv) > 2 else d.parent.parent / "tests/gt.json"
    s = json.loads(gt.read_text())["objects"]
    print(label, result, sum(a == b for a, b in zip(s, result)), "of", len(s))

# Check whether repeatable points alone can solve the register.
import cv2 as cv

cv.setNumThreads(1)


def extract(detector, f):
    frame = np.array(Image.open(f).convert("L"))
    kp, des = detector.detectAndCompute(frame, None)
    return np.array([u.pt for u in kp]), des


for kind, detector, norm in [
    ("SIFT", cv.SIFT_create(nfeatures=750), cv.NORM_L2),
    ("ORB", cv.ORB_create(nfeatures=750), cv.NORM_HAMMING),
]:
    obs = [extract(detector, f) for f in sorted(d.glob("field*.webp"))]
    plates = [extract(detector, f) for f in ref]
    values = np.zeros((3, 2, len(obs), len(ref)))
    matcher = cv.BFMatcher(norm)
    for i, (p1, x) in enumerate(obs):
        for j, (p2, y) in enumerate(plates):
            if x is None or y is None or len(y) < 2:
                continue
            match = matcher.knnMatch(x, y, k=2)
            for r, factor in enumerate((0.65, 0.75, 0.85)):
                selected = [a for a, b in match if a.distance < factor * b.distance]
                values[r, 0, i, j] = len(selected)
                if len(selected) < 3:
                    continue
                A = p1[[e.queryIdx for e in selected]]
                B = p2[[e.trainIdx for e in selected]]
                _, mask = cv.estimateAffinePartial2D(
                    A, B, method=cv.RANSAC, ransacReprojThreshold=4
                )
                if mask is not None:
                    values[r, 1, i, j] = int(mask.sum())
    for r, factor in enumerate((0.65, 0.75, 0.85)):
        for state in range(2):
            value = values[r, state]
            block = np.stack([value[:, ids == k].max(1) for k in labels], axis=1)
            result = "".join(labels[t] for t in linear_sum_assignment(-block)[1])
            print(
                kind,
                factor,
                ["ratio", "consensus"][state],
                result,
                sum(a == b for a, b in zip(s, result)),
                "of",
                len(s),
            )
