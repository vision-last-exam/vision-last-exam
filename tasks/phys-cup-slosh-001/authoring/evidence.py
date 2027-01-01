"""Rebuild the closest exchange from the released RGB windows and command logs."""
from pathlib import Path
import sys

import cv2 as cv
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "solution"))
import compute

*ids, images, tracks = compute.load(here.parent / "environment" / "assets")
cost = compute.costs(compute.observed(images), compute.predict(tracks))
best, first = compute.match(cost)
other, second = min((compute.match(cost, trip) for trip in best), key=lambda fit: fit[1])
swap = sorted(set(best) - set(other), key=lambda trip: trip[2])
assert len(swap) == 2 and {edge[:2] for edge in swap} == {edge[:2] for edge in set(other)-set(best)}
a, b = [edge[2] for edge in swap]
assert np.array_equal(tracks[a][:, :3], tracks[b][:, :3])

page = np.full((887, 1472, 3), 255, np.uint8)
ink = (55, 38, 18)
grey = (107, 89, 65)
teal = (111, 107, 0)
rust = (31, 71, 175)
rule = (233, 226, 218)
wash = (246, 247, 236)


def label(x, y, value, size=.62, colour=ink, bold=1):
    cv.putText(page, str(value), (x, y), cv.FONT_HERSHEY_SIMPLEX, size, colour, bold, cv.LINE_AA)


def line(x, y, u, v, colour=rule, width=1):
    cv.line(page, (x, y), (u, v), colour, width, cv.LINE_AA)


label(44, 40, "CUP SLOSH    /    NEAREST ALTERNATIVE", .58, teal, 2)
label(43, 89, "The same horizontal path, with and without vertical acceleration", 1.01, ink, 2)
label(44, 127, "Each column is one camera tick (41.7 ms). The left and right windows alternate. Read each row from left to right.", .64, grey)
for t in range(24):
    x = 176 + 52*t
    label(x + 10, 174, f"{t:02}", .54, (teal, rust)[t % 2], 2)
    for j, (l, r, k) in enumerate(swap):
        y = 187 + 203*j
        if t == 0:
            label(42, y+65, ids[2][k], .83, ink, 2)
            label(42, y+101, ids[0][l], .66, teal, 2)
            label(42, y+132, ids[1][r], .66, rust, 2)
        tile = images[t%2, (l, r)[t%2], t//2]
        page[y:y+186, x:x+45] = cv.resize(tile, (45, 186), interpolation=cv.INTER_NEAREST)

line(44, 607, 1422, 607)
label(44, 647, "Vertical command (m/s^2)", .71, ink, 2)
label(785, 647, "Joint fit cost by command", .71, ink, 2)
for j, k in enumerate((a, b)):
    colour = (teal, rust)[j]
    label(453+124*j, 646, ids[2][k], .64, colour, 2)
    label(1091+171*j, 686, ids[2][k], .60, grey, 2)
    track = tracks[k]
    x = np.rint(100 + 562 * track[:, 0] / track[-1, 0]).astype(int)
    y = np.rint(753 - 29*track[:, 3]).astype(int)
    for v in (-2, 0, 2):
        if j == 0:
            line(100, 753-29*v, 662, 753-29*v)
            label(52, 760-29*v, str(v), .54, grey)
    cv.polylines(page, [np.stack([x, y], -1).astype(np.int32)], False, colour, 2, cv.LINE_AA)
    line(785, 696+44*j, 1422, 696+44*j)
    l, r, k = swap[j]
    label(787, 727+44*j, f"{ids[0][l]}  +  {ids[1][r]}", .67, ink, 1)
    for i, m in enumerate((a, b)):
        if k == m:
            cv.rectangle(page, (1070+171*i, 699+44*j), (1215+171*i, 736+44*j), wash, -1)
        label(1088+171*i, 727+44*j, f"{cost[l,r,m]:.4f}", .67,
              teal if k == m else grey, 2 if k == m else 1)
label(92, 854, "0 s", .54, grey)
label(610, 854, f"{tracks[a][-1, 0]:g} s", .54, grey)
line(785, 784, 1422, 784)
direct = sum(cost[edge] for edge in swap)
label(787, 820, f"Recorded   {direct:.4f}      Exchanged   {direct+second-first:.4f}", .63, ink, 2)
label(787, 855, "Each cell minimizes over one shared starting time.", .56, grey)
assert cv.imwrite(str(here / "evidence.png"), page)
