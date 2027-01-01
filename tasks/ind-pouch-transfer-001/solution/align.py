"""Replay the visual observations, then locate both camera windows on each sound record."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linear_sum_assignment

# Fixed visual observations from bench.mp4. See the marked contacts and fold
# comparisons in authoring/README.md. The lists use clip-local frames only.
# These are video readings, not an automatic detector or a second source of GT.
CHAINS = [("F3", "D3"), ("F4", "D2"), ("F1", "D5"), ("F2", "D1"), ("F5", "D4")]
PICK = [[24, 39, 54], [16, 29, 35], [46], [22, 31, 48], [22, 28, 47]]
PLACE = [[35, 43], [20, 48], [50, 54], [12, 27, 39], [20, 48]]
SPACING = np.arange(138, 163)  # 4.6 to 5.4 seconds between clip starts
STARTS = np.arange(103)[:, None]


def envelope(audio, sigma=.75):
    # Short RMS windows. Compress peaks so that a smaller fold can break a tie
    # between two otherwise similar loud snaps.
    chunks = audio.astype(float).reshape(5, 300*40, 20)
    rms = np.mean(chunks**2, axis=2)**.5
    smoothed = gaussian_filter1d(np.sqrt(rms), 40*sigma, axis=1)
    return smoothed / smoothed.max(axis=1, keepdims=True)


def score(env, marks, start):
    indices = 40*(np.asarray(marks)[:, None, None]+start)
    return env[:, indices].mean(axis=1)


def align(audio, sigma=.75):
    env = envelope(audio, sigma)
    scores = []
    for i, (_, placement) in enumerate(CHAINS):
        end_marks = PLACE[int(placement[1:])-1]
        first = score(env, PICK[i], STARTS)
        last = score(env, end_marks, np.minimum(STARTS+SPACING, 240))
        scores.append(first+last)
    return assign(np.asarray(scores), CHAINS)


def assign(scores, chains):
    # Both windows must fit their record. They share a clock, but there is no
    # cross-trial constraint on the interval. Each sound record is used once.
    scores[:, :, STARTS+SPACING > 240] = -np.inf
    affinity = scores.max(axis=(2, 3))
    rows, sounds = linear_sum_assignment(-affinity)
    best = scores[rows, sounds]
    starts, shifts = np.unravel_index(best.reshape(5, -1).argmax(axis=1), best.shape[1:])
    result = {}
    for i, (flight, place) in enumerate(chains):
        result[f"P{i+1}"] = {"flight": flight, "place": place, "sound": f"S{sounds[i]+1}",
                             "pickup_ms": round(int(starts[i])*1000/30),
                             "placement_ms": round(int(starts[i]+SPACING[shifts[i]])*1000/30)}
    return {"cycles": result}, affinity


if __name__ == "__main__":
    work = Path(sys.argv[1])
    rate, pcm = wavfile.read(work/"microphone.wav")
    assert rate == 24000 and pcm.shape == (1200000,)
    answer, _ = align(pcm)
    (work/"answer.json").write_text(json.dumps(answer, indent=2)+"\n")
