"""Compare manually inspected rallies against the measured eye movements."""

from pathlib import Path

import numpy as np
from replay_evidence import CORNERS, extract, gf

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "environment" / "assets"
# Inspect reference.mp4 at normal frame size. Each row describes the final
# over-table pass, first visible floor contact (approx), next edit, next toss.
# Signs are in screen coordinates. Frame numbers are zero-based.
POINTS = [
    ("right", 675.8, 700.5, 757, 825),
    ("right", 10912.0, 10924.5, 11017, 11063),
    ("left", 7989.6, None, 8097, 8146),
    ("right", 16912.6, 16935, 16979, 17024),
]


def compare():
    tracks = extract(ASSETS, CORNERS)
    x = (tracks[:, 11] - tracks[:, 6]) / 2
    y = (tracks[:, 7] + tracks[:, 12]) / 2
    sweep = int(np.argmax(gf(x, 1.6, order=1)))
    vertical = gf(y, 2)
    peak = int(np.argmin(vertical))
    horizontal = gf(x, 1.6)
    reach = np.flatnonzero(horizontal > horizontal.max() - 0.18 * np.ptp(horizontal))
    low = int(reach[-1]) + 10
    first = int(np.argmax(vertical[:low]))
    second = low + int(np.argmax(vertical[low:peak]))
    print("Eye frames (right sweep, two downward peaks, upward extremum)")
    print(sweep, first, second, peak)
    print("Align the last crossing to the sweep without assuming a cut delay.")
    print("apex | direction | floor | edit | toss | event times minus eye peaks (s)")
    for direction, cross, bounce, cut, apex in POINTS:
        # Convert match-frame gaps to 30 Hz eye frames, using the same origin for every event.
        aligned = [
            None if f is None else sweep + (f - cross) * 1.001
            for f in (bounce, cut, apex)
        ]
        positions = ["-" if p is None else f"{p:.1f}" for p in aligned]
        deltas = [
            "-" if p is None else f"{(p - e) / 30:+.3f}"
            for p, e in zip(aligned, (first, second, peak))
        ]
        print(apex, direction, *positions, ", ".join(deltas), sep=" | ")


if __name__ == "__main__":
    compare()
