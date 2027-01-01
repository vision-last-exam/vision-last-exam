"""Strongly assisted controls. Supply two known tokens and even the number of targets."""

import json
import sys
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

cv2.setNumThreads(1)
base = Path(__file__).resolve().parents[1]
d = Path(sys.argv[1])
goalfile = d.parent / "gt.json"
if not goalfile.exists():
    goalfile = base / "tests" / "gt.json"
goal = set(json.loads(goalfile.read_text())["mixed"])


def arr(j):
    return np.array(Image.open(d / f"F{j:02}.webp").convert("L"))


key = arr(2)
anchors = [key[278:335, 570:650], key[300:358, 2270:2351]]
evidence = []
sizes = []
for j in range(1, 34):
    im = arr(j)
    scores = []
    for patch in anchors:
        q = []
        for r in (0.85, 1.0, 1.15):
            template = cv2.resize(patch, None, fx=r, fy=r)
            c = cv2.matchTemplate(im, template, cv2.TM_CCOEFF_NORMED)
            q.append(float(c.max()))
        scores.append(q)
    evidence.append(scores)
    sizes.append(
        (
            im.shape[0],
            im.mean(),
            im.std(),
            (im < 105).mean(),
            (d / f"F{j:02}.webp").stat().st_size,
        )
    )


def report(name, score):
    chosen = set((np.argsort(-score)[: len(goal)] + 1).tolist())
    print(
        name,
        "hits",
        len(chosen & goal),
        "of",
        len(goal),
        "misses",
        sorted(goal - chosen),
        flush=True,
    )


for q, x in enumerate(np.array(sizes).T):
    for polarity in (1, -1):
        report(("height mean std ink fileSize".split()[q], polarity), x * polarity)
evidence = np.array(evidence)
for label, q in [
    ("reduced", evidence[:, :, 0]),
    ("unit", evidence[:, :, 1]),
    ("large", evidence[:, :, 2]),
    ("all", evidence.max(2)),
]:
    for f in [np.min, np.mean, np.max]:
        report((label, f.__name__), f(q, axis=1))
print("positions and form order")
for j, r in enumerate(
    json.loads(
        (
            d.parent / "forms.json"
            if (d.parent / "forms.json").exists()
            else base / "authoring" / "forms.json"
        ).read_text()
    ),
    1,
):
    print(j, r["spelling"], [(i[1][0], i[2][0]) for i in r["where"]])
