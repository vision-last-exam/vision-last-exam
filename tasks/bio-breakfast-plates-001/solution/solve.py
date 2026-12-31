"""Worked solution with visual and spoken checkpoints for this recording."""
import json
import os
import wave
from pathlib import Path
import cv2
import numpy as np

cv2.setNumThreads(1)
root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))


def yolks(im, threshold=110):
    h, s, v = cv2.split(cv2.cvtColor(im, cv2.COLOR_BGR2HSV))
    mask = ((s > threshold) & (h > 3) & (h < 30) & (v > 55)).astype("uint8")
    _, _, stats, centers = cv2.connectedComponentsWithStats(mask)
    return np.array([(x, y, a[-1]) for (x, y), a in
                     zip(centers[1:], stats[1:]) if a[-1] > 120])


def pick(dots, xy, radius=29):
    distances = np.linalg.norm(dots[:, :2] - xy, axis=1)
    j = distances.argmin()
    assert distances[j] < radius, (dots, xy)
    return dots[j]


def sample(name, frames):
    cap = cv2.VideoCapture(str(root / (name + ".mp4")), cv2.CAP_FFMPEG,
                           [cv2.CAP_PROP_N_THREADS, 1])
    out = {}
    for i in range(max(frames) + 1):
        assert cap.grab()
        if i in frames:
            out[i] = yolks(cap.retrieve()[1])
    cap.release()
    return out


def inspect_audio(stem, times):
    with wave.open(str(root / (stem + ".wav")), "rb") as src:
        rate = src.getframerate()
        samples = np.frombuffer(src.readframes(src.getnframes()), "<i2")
        for start, stop in times:
            segment = samples[int(rate*start):int(rate*stop)].astype(float)
            assert np.sqrt(np.mean(segment**2)) > 25


# Listening annotations, in seconds. Earlier 4-16 distinguishes "his"
# bread cut in two from "our toast". Serving 1-7 links "mine" to the
# close speaker taking two square slices by the window. At 18-23 the other
# cook offers to take the bad ones. At 29-36 a plan is revised mid-action.
inspect_audio("earlier", [(4, 8), (12, 16)])
inspect_audio("serving", [(1, 7), (18, 23), (29, 36)])
owners = {"window": "W", "square_by_toaster": "S", "cut": "G", "holding": "U"}
w = sample("watch", [174, 260, 350, 382, 423, 510, 532, 570, 750])
s = sample("sleeve", [357, 458, 690, 741, 765])
origin = {}
for file in ("D", "FA", "EB", "C"):
    row = yolks(cv2.imread(str(root / (file + ".png"))))
    assert len(row) == len(file)
    origin.update(zip(file, sorted(row, key=lambda p: p[0])))

# Rack. Two eggs are still in the pan with the spread yolk to the right.
# The single egg already on the plate came from the preceding batch.
rack = yolks(cv2.imread(str(root / "rack.png")))
assert len(rack) == 3
rack_single = "D"
damaged = max("FA", key=lambda k: origin[k][2])
mate = next(k for k in "FA" if k != damaged)
# Watch 174, upper marbled yolk and lower dark-rimmed egg are the pair.
# The right egg has a separate orange drip below the yolk. It leaves
# through the fingers to the window toast by frame 260.
for xy in [(233, 188), (193, 289), (282, 229)]:
    pick(w[174], xy)
pick(w[260], (315, 202))
# Sleeve 357, 458, 741. The two remaining rack eggs go by spatula
# onto the two square slices. At 458 the spread one is still in hand.
for i, pair in [(357, [(333, 115), (393, 226)]),
                (458, [(337, 77), (269, 259)]),
                (741, [(311, 124), (350, 60)])]:
    for point in pair:
        pick(s[i], point)

# Board. The broad crescent, with a thin white horn and a browned inner
# fork, is below the compact egg. The final single fills the vacant side.
# Register this plate by the red scissors at the edge of the counter.
board = yolks(cv2.imread(str(root / "board.png")))
compact, crescent = sorted(board, key=lambda p: p[1])
left, right = sorted("EB", key=lambda k: origin[k][0])
objects = {left: compact[:2], right: crescent[:2]}
center = np.array([525, 390])
axis = np.array([185, 350]) - center
target_center = np.array([271, 136])
target_axis = np.array([304, 370]) - target_center
angle = np.arctan2(*target_axis[::-1]) - np.arctan2(*axis[::-1])
co, si = np.cos(angle), np.sin(angle)
rotation = np.array([[co, -si], [si, co]])
positions = {k: target_center + .44 * rotation @ (xy-center)
             for k, xy in objects.items()}
dots = np.array([p for p in w[350] if 190 < p[0] < 350 and 70 < p[1] < 195])
assert len(dots) == 3
initial = {k: pick(dots, xy, 35) for k, xy in positions.items()}
unused = [p for p in dots if all(np.linalg.norm(p[:2]-q[:2]) > 5 for q in initial.values())]
assert len(unused) == 1
initial["C"] = unused[0]
# Lift preserves the triangle, including the dark toasted fork between
# the two upper whites. The left hand removes the upper left. The bare
# right hand later takes the lower one to the split bread. The remaining
# crescent is carried back to the counter.
low = max(initial, key=lambda k: initial[k][1])
upper = sorted(set(initial) - {low}, key=lambda k: initial[k][0])
for i, expected in [(382, [(293, 163), (419, 169), (342, 278)]),
                    (423, [(276, 193), (478, 288), (386, 417)]),
                    (510, [(246, 166), (332, 208)]),
                    (532, [(253, 181), (366, 177)]),
                    (570, [(509, 93), (94, 163), (110, 226)]),
                    (750, [(655, 28), (258, 168), (292, 235)])]:
    for point in expected:
        pick(w[i], point)
# Alternate view sees returned plate and two stove plates.
pick(s[690], (460, 119))
for xy in [(241, 43), (227, 193), (219, 265)]:
    pick(s[765], xy)

contents = {"window": [rack_single, upper[0]], "square_by_toaster": [mate, damaged],
            "cut": [low], "holding": [upper[1]]}
assigned = {egg: owners[plate] for plate in contents for egg in contents[plate]}
answer = "".join(assigned[egg] for egg in "ABCDEF")
(root / "answer.json").write_text(json.dumps({"plates": answer}) + "\n")
