"""Reidentify each file in the source and compare the relative spacing between exposures and electrical transients."""

from pathlib import Path
import sys, zipfile, io, itertools, json
from PIL import Image
import numpy as np
from scipy.io import loadmat
from scipy.signal import find_peaks

task = Path(__file__).resolve().parents[1]
data = Path(sys.argv[1])
d = task / "environment/assets"
truth_path = task / "tests/gt.json"
if len(sys.argv) > 2:
    d = Path(sys.argv[2]) / "assets"
    truth_path = d.parent / "gt.json"
wave = loadmat(data / "Data_for_Fig_03.mat")["data2"].reshape(-1)
# Use independent first differences after a five-sample running average.
means = np.convolve(wave, np.ones(5) / 5, mode="valid")
amp = np.abs(means[10:] - means[:-10])
k = find_peaks(amp, distance=27000, height=0.62)[0]
peaks = np.array([int(i) + 7 for i in k if i > 3000000])
print("field peak candidates", peaks)
assert len(peaks) == 8
events = {}
for label in "ABCDEF":
    a = np.loadtxt(d / (label + ".csv"))
    assert a.shape == (12800,)
    matches = []
    for j, p in enumerate(peaks, 1):
        for r in range(p - 100, p + 101):
            if abs(wave[r] - a[8000]) > 1e-6:
                continue
            if np.max(abs(wave[r - 8000 : r + 4800] - a)) < 1e-6:
                matches.append((j, r))
    assert len(matches) == 1, (label, matches)
    events[matches[0][0]] = label
    print(label, matches)
assert len(events) == 6
# Compare every first frame to each entire figure archive. Each sequence is a prefix.
video = {}
numbers = {}
for j in range(9, 15):
    with zipfile.ZipFile(data / f"Data_for_Fig_{j:02}.zip") as z:
        files = sorted(k for k in z.namelist() if k.endswith(".jpg"))
        arr = np.stack(
            [
                np.asarray(Image.open(io.BytesIO(z.read(k))).convert("L"), float)
                for k in files
            ]
        )
        candidates = []
        for v in range(1, 7):
            path = d / f"V{v}_00.webp"
            candidates.append(
                (np.mean((np.array(Image.open(path).convert("L")) - arr[0]) ** 2), v)
            )
        (_, v), nextbest = sorted(candidates)[:2]
        names = sorted(d.glob(f"V{v}_*.webp"))
        check = np.stack([np.asarray(Image.open(p).convert("L"), float) for p in names])
        rmse = np.sqrt(np.mean((check - arr[: len(names)]) ** 2, axis=(1, 2)))
        print(
            j,
            "V",
            v,
            "peak frame",
            files[len(names) - 1],
            "max rms",
            rmse.max(),
            "next initial",
            nextbest[0] ** 0.5,
        )
        assert rmse.max() < 4 and rmse[0] ** 2 < nextbest[0]
        video[v] = int(Path(files[len(names) - 1]).stem)
        numbers[j] = v
assert len(video) == len(numbers) == 6
order = sorted(video, key=video.get)
stamps = np.array(sorted(video.values()))
ranked = []
for perm in itertools.combinations(range(8), 6):
    offsets = peaks[list(perm)] - 250 * stamps
    ranked.append((int(np.ptp(offsets)), tuple(i + 1 for i in perm)))
ranked.sort()
print("clock spread best and second", ranked[:2])
assert ranked[0][0] < 300 < ranked[1][0]
labels = dict(zip(order, ranked[0][1]))
links = "".join(events[labels[i]] for i in range(1, 7))
assert labels[numbers[12]] == 4 and labels[numbers[14]] == 8
truth = {"links": links, "catch": events[8], "restart": events[4]}
assert truth == json.loads(truth_path.read_text())
print(truth)
