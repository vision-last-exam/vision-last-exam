"""Run with the path of a copy of environment/assets as the sole argument."""
import itertools
from pathlib import Path
import sys
from scipy.signal import find_peaks
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "solution"))
from recover import clicks, measure, registered, strokes

work = Path(sys.argv[1])
frames = registered(work)
wav = clicks(work)
hits = strokes(frames)
print("Arm cycles by threshold", [(a, len(strokes(frames, a))) for a in (3, 4, 5, 6)])
print("Audio candidates", len(find_peaks(wav, distance=3, height=300)[0]))
print("Loudest", sorted(hits, key=lambda h: -max(wav[h[0]:h[0]+6]))[:3])
outs = {}
for p in itertools.product(range(-2, 3), range(-2, 3), (7, 8, 9)):
    detected = []
    for hit in hits:
        same, release = measure(frames, hit, *p)
        if same > .9 or release < .5:
            detected.append(hit[0])
    result = tuple(detected)
    outs[result] = outs.get(result, 0) + 1
print("Silent diagnostic, perturbed windows", outs)
