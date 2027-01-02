"""From task root, pass the videos directory extracted from the source tar."""

import sys, json
from pathlib import Path
import numpy as np, cv2 as cv

folder = Path(sys.argv[1])
b = Path("environment/assets")
meta = json.loads(Path("authoring/draw.json").read_text())
fields = [np.array(meta[k]) for k in ("left", "right")]
w = meta["side"]
N = meta["frames"]
source = cv.VideoCapture(str(folder / "B2.mp4"))
x = cv.VideoCapture(str(b / "channel.mp4"))
assert x.get(7) == N and source.get(7) >= N and source.get(5) == x.get(5) == 30
error = []
for i in range(N):
    a = source.read()[1][:, :, 1]
    v = np.hstack([a[y : y + w, x0 : x0 + w] for x0, y in fields])
    u = x.read()[1][:, :, 1]
    error.append(float(cv.absdiff(u, v).mean()))
print(
    "frame mean absolute difference, min median max", np.percentile(error, [0, 50, 100])
)
assert max(error) < 8
grid = np.loadtxt(
    folder / "B2_ortho_coord.csv", skiprows=1, delimiter=",", usecols=(0, 1)
)
raw_width = a.shape[1]
assert len(grid) % raw_width == 0
grid = grid.reshape(raw_width, -1, 2)
print("video rows and grid rows", a.shape[0], grid.shape[1])
# The archived local coordinates use positive y upwards. Pixel-centre
# translations are unaffected by any common one-row origin shift.
centres = []
for ix, iy in fields:
    i = ix + w // 2
    j = iy + w // 2
    centres.append(grid[i - 1 : i + 1, j - 1 : j + 1].mean(axis=(0, 1)))
xy = (centres[1] - centres[0]) * [1, -1]
print("offset m", xy)
assert np.array_equal(
    xy.round(4), json.loads(Path("tests/gt.json").read_text())["offset"]
)
print(
    "integer lattice offsets within the error disk",
    sum(i * i + j * j <= 15**2 for i in range(-15, 16) for j in range(-15, 16)),
)
