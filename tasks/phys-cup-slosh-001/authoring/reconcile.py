"""Rebuild every labelled input from the source archive specified in the README."""
import hashlib
import json
import sys
import zipfile
from pathlib import Path

import cv2 as cv
import numpy as np

root = Path(__file__).resolve().parents[1]
assets = root / "environment" / "assets"
source = json.loads((root / "authoring" / "source.json").read_text(encoding="utf-8"))
gold = json.loads((root / "tests" / "gt.json").read_text(encoding="utf-8"))
original = Path(sys.argv[1])
cv.setNumThreads(1)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

pairs = {}
stems = set()
for record in source["takes"]:
    video = original / "Videos" / record["capture"]
    csv = original / "Trajectories" / record["command"]
    assert csv.stem == video.stem == record["take"] and csv.stem not in stems
    stems.add(csv.stem)
    assert digest(video) == record["video_sha256"] and digest(csv) == record["track_sha256"]
    track = np.loadtxt(csv, delimiter=",", skiprows=1)[:,[0,7,8,9]]
    obs = np.loadtxt(assets / "motion" / (record["M"]+".csv"), delimiter=",", skiprows=1)
    assert np.allclose(track, obs, rtol=1e-10, atol=1e-10)
    start, stop = record["start_frame"], record["end_frame_inclusive"]
    assert stop-start == 23
    stream = cv.VideoCapture(str(video))
    assert abs(stream.get(cv.CAP_PROP_FPS)-24000/1001)<.001
    frames = []
    for t in range(stop+1):
        ok, image = stream.read()
        assert ok
        if t >= start:
            frames.append(cv.resize(image,(480,270),interpolation=cv.INTER_AREA))
    stream.release()
    for side, col in [("L",186), ("R",330)]:
        ix = list(range("LR".index(side), 24, 2))
        assert source["relative_frames"][side] == ix
        tiles = np.array(frames)[ix, 32:156, col:col+30]
        sheet = tiles.reshape(2,6,124,30,3).transpose(0,2,1,3,4).reshape(248,180,3)
        path = assets / "strips" / (record[side]+".png")
        assert np.array_equal(sheet, cv.imread(str(path))), path.name
        pairs[record[side]] = record["M"]
assert len(stems)==15 and len(pairs)==30 and pairs==gold
print(f"All {len(stems)} video/command joins, {len(pairs)*len(ix)} unsegmented colour windows and {len(pairs)} labels verified.")
