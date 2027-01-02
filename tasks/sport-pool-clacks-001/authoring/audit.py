"""Run against the actual blind assets with the task's Python packages."""
import sys
from pathlib import Path

import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, correlate, sosfilt

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import replay

assets = root / "environment" / "assets"
v = replay.read_table(assets / "table.mp4")
rate, data = wavfile.read(assets / "room.wav")
for w in (1, 5, 10, 20, 30, 40):
    report = []
    for sep in (100, 120, 150):
        results = replay.clacks(data, w, sep)
        report.append(tuple(round(i[0], 5) for i in results))
    print("window ms", w, "attacks for each gap", report)

for y in (263, 265, 267, 269):
    for threshold in (78, 80, 82):
        fits = replay.motions(v, y, threshold)
        u, w, z = fits["pale"]
        print("row and threshold", y, threshold)
        for name, before, after in (("bright", u, w), ("dark", w, z)):
            a, b = fits[name]
            t = replay.kink(a, b)
            print(name, "kink", round(t, 2), "speeds", round(float(a[0]), 2),
                  round(float(b[0]), 2), "opposite change",
                  bool((after[0]-before[0]) * (b[0]-a[0]) < 0))

# Locate the number patch on the purple solid. Compare before/after slopes.
badges = [int(np.flatnonzero(v[n][265:272, 788:840, 1].mean(axis=0) > 80)[0])+788
          for n in range(217, 229)]
print("purple patch", badges)
print("solid blue left edge", [
    int(np.argmax(v[n][263, 250:370, 0].astype(float) - v[n][263, 250:370, 2] > 7))+250
    for n in range(235, 254)
])

# The earliest milliseconds offer a coarse left-right test, not a calibrated azimuth.
filtered = sosfilt(butter(3, 4000, "highpass", fs=rate, output="sos"), data.astype(float), axis=0)
for t in (3.238, 3.751, 4.063, 4.258):
    region = filtered[round((t-.03)*rate):round((t+.02)*rate)]
    i = np.flatnonzero(abs(region).max(axis=1) > .35*abs(region).max())[0]
    direct = region[i-12:i+38]
    print("time and L-R lag in samples", t, int(np.argmax(correlate(*direct.T)) - len(direct)+1))
