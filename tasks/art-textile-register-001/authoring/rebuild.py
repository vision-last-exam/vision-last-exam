"""Generate the pure numerical sensor observations and known acquisition log."""

import csv
import hashlib
import json
import random
import sys
from pathlib import Path

import cv2
import numpy as np

d = Path(sys.argv[1])
out = Path(sys.argv[2])
out.mkdir(exist_ok=True)
if any(out.iterdir()):
    raise ValueError("Expected an empty output directory")
meta = json.loads(Path(__file__).with_name("provenance.json").read_text())
plates = {}
for p in "ABC":
    f = d / (p + ".jpg")
    assert hashlib.sha256(f.read_bytes()).hexdigest() == meta[p]["asset_sha256"]
    plates[p] = cv2.imread(str(f))[:, :, 1]


def write(name, labels, body):
    with (out / name).open("w", newline="") as stream:
        x = csv.writer(stream, lineterminator="\n")
        x.writerow(labels)
        x.writerows(body)


def read(pic, xy):
    (x, y) = xy
    means = []
    assert 22 <= x < pic.shape[1] - 22 and 22 <= y < pic.shape[0] - 22
    for r in (0, 1, 2, 4, 7, 13, 22):
        a = pic[y - r : y + r + 1, x - r : x + r + 1]
        means.append((int(a.sum()) + a.size // 2) // a.size)
    return [a - b for (a, b) in zip(means, means[1:])]


def design():
    # Span each endpoint of the permitted step ranges in the calibration survey.
    # Internal values avoid accidental repeated endpoints.
    rng = random.Random(1240826)
    nominal = np.array([[56, 0]] * 5 + [[0, 56]] * 5)
    dev = np.array([[rng.randrange(-6, 7, 2) for j in range(20)] for i in range(8)])
    for k in range(20):
        lo, hi = rng.sample(range(8), 2)
        dev[lo, k] = -8
        dev[hi, k] = 8
    shifts = np.array([[rng.randrange(-4, 5, 2) for j in range(2)] for i in range(10)])
    return nominal + dev.reshape(8, 10, 2), shifts, np.array([2, -4])


def lattice(steps):
    x = np.vstack(([0, 0], steps[:5].cumsum(axis=0)))
    y = np.vstack(([0, 0], steps[5:].cumsum(axis=0)))
    return y[:, None] + x[None, :]


def geometry(g, center, steps, shifts, head):
    frame = np.diag([g.choice((-1, 1)), g.choice((-1, 1))])
    if g.randrange(2):
        frame = frame[::-1]
    intended = lattice(steps) @ frame.T
    intended += center - intended[-1, -1] // 4 * 2
    delta = lattice(shifts)
    delta += (np.indices((6, 6)).sum(axis=0) % 2)[..., None] * head
    sensor = intended + delta @ frame.T
    return intended, sensor, frame


def legible(g):
    while True:
        locations = []
        for row in range(6):
            locations.extend(((row, i) for i in g.sample(range(6), 3)))
        if all((sum((i == k for (_, i) in locations)) == 3 for k in range(6))):
            # Disallow symmetric or almost-symmetric masks that could mask direction.
            m = np.zeros((6, 6), bool)
            for rc in locations:
                m[rc] = True
            variants = [np.rot90(m, t) for t in range(1, 4)] + [
                np.rot90(m.T, t) for t in range(4)
            ]
            if max(((m & v).sum() for v in variants)) > 14:
                continue
            return sorted(locations)


# Survey and donor neighborhoods on corresponding visual repeat bands.
cases = [
    ("B", (2170, 1110), (808, 1116)),
    ("A", (2742, 2084), (1924, 2092)),
    ("C", (1472, 656), (2478, 624)),
    ("B", (382, 2372), (1736, 2338)),
    ("C", (2754, 910), (1702, 928)),
    ("A", (604, 540), (1422, 556)),
    ("B", (1492, 454), (1452, 1094)),
    ("A", (2140, 534), (1298, 518)),
]
g = random.Random(664697)
noise = random.Random(741789)
shuffle = random.Random(472397)
footprints = []
rows = []
queries = []
truth = {}
steps, shifts, head = design()
truth["calibration"] = shifts.ravel().tolist() + head.tolist()
details = {"calibration": truth["calibration"]}
for index, (tag, center, copy) in enumerate(cases, 1):
    name = "R%02d" % index
    W, Q, frame = geometry(g, np.array(center), steps[index - 1], shifts, head)
    V = Q + np.array(copy) - np.array(center)
    measured = legible(g)
    bad = g.choice(measured)
    requested = g.sample(
        [(j, i) for j in range(6) for i in range(6) if (j, i) not in measured], 3
    )
    footprints.extend(([name, *rc] for rc in measured))
    shuffle.shuffle(measured)
    faulty_id = measured.index(bad) + 1
    truth[name] = [tag, faulty_id, *bad, *W[bad].tolist()] + [
        v for ij in requested for v in W[ij].tolist()
    ]
    details[name] = dict(
        plate=tag,
        nominal_scan=W.tolist(),
        sensor_scan=Q.tolist(),
        frame=frame.tolist(),
        replaced_index=bad,
        foreign_center=V[bad].tolist(),
        rows_in_ID_order=measured,
    )
    for label, rc in enumerate(measured, 1):
        xy = V[rc] if rc == bad else Q[rc]
        raw = read(plates[tag], xy)
        rows.append(
            [name, label]
            + [v + noise.randint(-s, s) for (v, s) in zip(raw, [2, 2, 2, 1, 1, 1])]
        )
    for k, rc in enumerate(requested, 1):
        queries.append([name, k, *rc])
write("footprint.csv", ["record", "row", "col"], footprints)
write("readings.csv", ["record", "sample", "d1", "d2", "d3", "d4", "d5", "d6"], rows)
write("targets.csv", ["record", "target", "row", "col"], queries)
(out / "answer.json").write_text(json.dumps(truth, indent=2) + "\n")
(out / "acquisition.json").write_text(json.dumps(details, indent=2) + "\n")
