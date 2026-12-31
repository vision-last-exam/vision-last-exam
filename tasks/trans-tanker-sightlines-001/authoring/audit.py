"""Run from the task directory to render a local frame ledger and test robustness."""
import csv
from itertools import product
from pathlib import Path
import sys

import cv2
import numpy as np

cv2.setNumThreads(1)
out = Path(sys.argv[1])
out.mkdir(exist_ok=True)
with open('solution/roster.tsv') as file:
    order = list(csv.DictReader(file, delimiter='\t'))
p = cv2.VideoCapture('environment/assets/pass.mp4', cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 1])
cursor = 0
sheets = []
for index, row in enumerate(order, 1):
    t = int(row['frame'])
    while cursor < t:
        assert p.grab()
        cursor += 1
    ok, image = p.read()
    cursor += 1
    assert ok
    left = 0 if t < 1300 else 185 if t < 1430 else 390
    tile = image[25:253, left:left+410].copy()
    cv2.putText(tile, f"{index}   f{t}   {row['tag']}", (5, 20),
                cv2.FONT_HERSHEY_SIMPLEX, .52, (15, 15, 220), 2)
    sheets.append(tile)
    if index % 16 == 0:
        page = np.vstack([np.hstack(sheets[i:i+4]) for i in range(0, 16, 4)])
        cv2.imwrite(str(out / f"sheet{index//16}.png"), page)
        sheets.clear()
assert not sheets and len(order) == 64
p.set(1, 2119)
f = p.read()[1].astype(float)
q = []
for a, b, w, s in product(range(-3, 4), range(-3, 4), (2, 3), (-1, 0, 1)):
    line = f[151+a:174+b].mean(axis=(0, 2))
    xx = np.array([x-w+line[x-w:x+w+1].argmin() for x in (122,131,140)])
    gap = abs(xx-(130+s))
    q.append([*xx, gap.argmin(), np.sort(gap)[1]-gap.min()])
print("trials", len(q), "min", np.min(q, axis=0), "max", np.max(q, axis=0))
p.release()
