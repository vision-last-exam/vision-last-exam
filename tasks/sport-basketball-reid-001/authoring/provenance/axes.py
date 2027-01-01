import json
import random
import sys
from pathlib import Path

task = Path(sys.argv[1])
path = task / "environment/assets/proposals.json"
key = task / "tests/gt.json"
data = json.loads(path.read_bytes())
gt = json.loads(key.read_bytes())
rng = random.Random(344624)
flips = {}
for group, frames in data.items():
    if group == "unplaced":
        continue
    for k, frame in sorted(frames.items()):
        items = frame["proposals"]
        mean = sum(p["location_xy"][0] for p in items) / len(items)
        if group == "snapshots":
            flips[k] = rng.randrange(4)
        for p in items:
            xy = p["location_xy"]
            xy[0] = round((xy[0] - mean) * (-1 if flips.get(k, 0) & 1 else 1), 5)
            xy[1] = round((xy[1] - 240) * (-1 if flips.get(k, 0) & 2 else 1), 5)
            xy[:] = [50 * round(xy[0] / 50), 32 * round(xy[1] / 32)]
gt["reflections"] = flips
for p, o in [(path, data), (key, gt)]:
    p.write_bytes((json.dumps(o, indent=2) + "\n").encode())
