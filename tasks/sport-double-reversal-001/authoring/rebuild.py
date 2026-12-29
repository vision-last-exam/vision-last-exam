"""Audit the distributed assets and all shot means against the named public snapshot.

python authoring/rebuild.py /path/to/source
The source folder contains the two original MP4s and boxes.parquet. Requires pyarrow.
"""
import argparse
from itertools import product
import json
import random
from pathlib import Path

import pyarrow.parquet as pq

TASK = Path(__file__).resolve().parents[1]
ASSETS = TASK / "environment" / "assets"
CLIPS = ["F_20200220_1_0030_0060", "F_20200220_1_0060_0090"]


def extract(folder):
    ids = json.loads((TASK / "authoring/ids.json").read_text())
    assert len(ids) == len(set(ids.values())) == 20
    assert set(ids.values()) == set(range(22)) - {4, 5}
    records = {}
    for k, name in enumerate(CLIPS):
        src = folder / (name + ".mp4")
        assert src.read_bytes() == (ASSETS / f"part{k + 1}.mp4").read_bytes()
        table = pq.read_table(folder / "boxes.parquet",
                              columns=["frame", "track_id", "x", "y", "w", "h"],
                              filters=[("sequence", "=", name)])
        for row in table.to_pylist():
            if row["track_id"] not in ids.values():
                continue
            f = row["frame"]
            key = (750 * k + f, row["track_id"])
            box = [row[c] for c in "xywh"]
            assert 0 <= f < 750 and key not in records
            assert all(int(a) == a for a in box) and min(box[2:]) > 0
            records[key] = list(map(int, box))
    assert len(records) == 30000
    # Verify that the two independently numbered files preserve the same IDs.
    def center(box):
        x, y, w, h = box
        return complex(x + w / 2, y + h / 2)
    for i in ids.values():
        dist = {j: abs(center(records[749, i]) - center(records[750, j]))
                for j in ids.values()}
        assert dist[i] < 6 and dist[i] < min(d for j, d in dist.items() if j != i)
    # Independent end labels, sorted in the roster to avoid leaking correspondences.
    rng = random.Random(314159)
    ends = {}
    for side in "WB":
        labels = [f"{side}{n}" for n in range(11, 21)]
        rng.shuffle(labels)
        ends.update(zip(sorted(k for k in ids if k[0] == side), labels))
    opening = {label: records[235, i] for label, i in ids.items()}
    closing = {ends[label]: records[1401, i] for label, i in ids.items()}
    roster = dict(opening=dict(frame=235, boxes=dict(sorted(opening.items()))),
                  closing=dict(frame=1401, boxes=dict(sorted(closing.items()))))
    positions = {}
    for label, i in ids.items():
        p = [2 * records[t, i][0] + records[t, i][2] for t in range(1500)]
        positions[label] = [sum(p[t:t + 25]) for t in range(1476)]
    return roster, dict(ends=ends, rolling=positions)


def compact(tracks):
    from enumerate_play import candidates
    rolling, ends = tracks["rolling"], tracks["ends"]
    hits = list(candidates({k: v[::25] for k, v in rolling.items()}, floor=60))
    times = {t for _, t, _ in hits}
    choices = [sorted(set(axis)) for axis in zip(*times)]
    assert len(hits) == len(times) == 8 and times == set(product(*choices))
    assert len(choices[1]) == 1
    matchings = {tuple((w, b) for w, b, _ in rows) for _, _, rows in hits}
    assert len(matchings) == 1
    pairs = []
    for w, b in matchings.pop():
        x, y = rolling[w], rolling[b]
        def crossing(start, stop):
            target = x[25*stop] - y[25*stop]
            i = next(i for i in range(25*start+1, 25*stop+1) if (x[i]-y[i])*target > 0)
            return i+12, (x[i]+y[i])/100

        events = {(crossing(a, b0), crossing(b0, c)) for a, b0, c in times}
        assert len(events) == 1
        gaps = {str(s): (x[25*s]-y[25*s])/50 for s in choices[0]+choices[1]}
        pairs.append(dict(white=w, blue=b, end=[ends[w], ends[b]], gaps=gaps,
                          crossings=[list(mark) for mark in events.pop()]))
    return dict(shots=dict(a=choices[0], b=choices[1][0], c=choices[2]), pairs=pairs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("--write", action="store_true", help="Replace tests/gt.json after source checks")
    args = parser.parse_args()
    anchors, tracks = extract(args.source)
    assert anchors == json.loads((ASSETS / "roster.json").read_text())
    gt = compact(tracks)
    path = TASK / "tests/gt.json"
    if args.write:
        rows = ",\n    ".join(map(json.dumps, gt["pairs"]))
        path.write_bytes(('{\n  "shots": ' + json.dumps(gt["shots"]) +
                          ',\n  "pairs": [\n    ' + rows + '\n  ]\n}\n').encode())
    assert gt == json.loads(path.read_text())
    print("Verified both videos, 30,000 boxes, 40 anchors and the compact GT for all eight edits.")
