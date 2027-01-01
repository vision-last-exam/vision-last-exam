"""Reconstruct steering and trigger balance from calibration and the two masked videos."""
import json
from pathlib import Path
import sys

import cv2
import numpy as np


def average(x, shift, count):
    i = np.arange(len(x))[:, None] + np.arange(shift, shift + count)
    return x[i.clip(0, len(x) - 1)].mean(1)


def tracker():
    engine = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_ULTRAFAST)
    engine.setFinestScale(1)
    engine.setGradientDescentIterations(12)
    engine.setPatchStride(4)
    return engine


def steering(sample, test, y):
    # A signed impulse response lets the same filter handle left and right turns.
    # Fit from sliding windows of six frames. Use the fitted signal's RMS to
    # compensate for ridge shrinkage, then limit each hypothesis to full throw.
    targets = average(y, 0, 6)[12:-34]
    estimates = []
    for span in (3, 6, 10):

        def design(x):
            seq = np.stack([average(x, d, span) for d in range(-8, 31, 4)])
            return np.concatenate([seq, np.diff(seq, axis=0)]).transpose(2, 1, 0)

        train = design(sample)[:, 12:-34].astype(float)
        query = design(test)[:, 18:-30:6]
        scale = np.sqrt((train**2).mean(1, keepdims=True)) + 1e-5
        train = (train / scale).clip(-3, 3)
        query = (query / scale).clip(-3, 3)
        m = train.transpose(0, 2, 1)
        for penalty in (0.01, 0.1):
            coef = np.linalg.solve(
                m @ train + penalty * len(targets) * np.eye(m.shape[1]), (m @ targets)[:, :, None]
            )
            fit = (train @ coef)[:, :, 0]
            result = (query @ coef)[:, :, 0]
            gain = np.sqrt(np.mean(targets**2) / (np.mean(fit**2, 1)[:, None] + 1e-6))
            estimates.extend((result * gain).clip(-1, 1))
    return np.mean(estimates, 0)


def lamps(frame):
    # Score both rear lamps independently. They can disappear behind the rail.
    b, g, r = frame[162:242, 283:481].astype("f").transpose(2, 0, 1)
    red = r - 0.72 * g - 0.28 * b
    light = np.maximum(0, red - 45) * ((r - 98) / 50).clip(0, 1)
    a, b = [cv2.boxFilter(part, -1, (13, 5)).max() for part in (light[:, :97], light[:, 100:])]
    return min(100, max(a, b)), min(70, min(a, b))


def observe(path):
    far, near = tracker(), tracker()
    stream = cv2.VideoCapture(str(path))
    previous = prior = None
    motion, rear, lights = [], [], []
    while True:
        ok, image = stream.read()
        if not ok:
            break
        assert image.shape[:2] == (256, 768)
        full = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        full = cv2.copyMakeBorder(full, 112, 64, 0, 0, cv2.BORDER_REFLECT_101)
        view = cv2.resize(full, (352, 198), interpolation=cv2.INTER_AREA)
        tail = cv2.resize(full, (384, 216), interpolation=cv2.INTER_AREA)
        if previous is None:
            previous, prior = view, tail
        # Leave a margin around the fixed side mask to avoid its stationary edges.
        dx = far.calc(previous, view, None)[49:93, 52:300, 0]
        dx = np.concatenate((dx[:, :32].ravel(), dx[:32, 32:88].ravel(), dx[:, 88:].ravel()))
        motion.append((dx.mean(), np.median(dx)))
        rear.append(np.median(near.calc(prior, tail, None)[148:166, 157:227, 0]))
        lights.append(lamps(image))
        previous, prior = view, tail
    stream.release()
    assert len(motion) == 600
    return np.array(motion), np.array(lights), np.array(rear)


def countersteer(base, motion, rear):
    # The camera can keep turning after a steering reversal. Compare the
    # speeds on either side of the response. The peak alone has no sign cue.
    speed = motion.mean(1)
    before = average(speed, -4, 10)[18:-30:6]
    after = average(speed, 8, 10)[18:-30:6]
    turn = average(speed, 4, 10)[18:-30:6]
    fast = ((np.maximum(abs(before), abs(turn)) - 5) / 3).clip(0, 1)
    reversal = ((before - after) / 3).clip(-1, 1)
    estimate = base + fast * (reversal - base)
    # Nearby objects sweeping across the rear can obscure both tail lamps.
    # Apply a weak steering-away prior only when the learned signal is weak.
    sweep = average(rear.clip(-8, 8), -6, 18)[18:-30:6]
    confidence = ((abs(sweep) - 1.35) / 1.65).clip(0, 1)
    confidence *= ((0.8 - abs(base)) / 0.55).clip(0, 1)
    return estimate + confidence * (np.sign(sweep) - estimate)


def triggers(motion, lights):
    bright, dim = lights.T
    raw = bright + dim
    # Continuously luminous lamps (night running lights) are unreliable.
    stop = np.zeros_like(raw) if np.median(raw) > 120 else ((raw - 26) / 72).clip(0, 1)
    speed = abs(motion.mean(1))
    upcoming = average(speed, 6, 6)
    rising = ((upcoming - average(speed, -4, 6) + 2.5) / 3).clip(0, 1)
    strong = ((upcoming - 7) / 3).clip(0, 1)
    return average(1 - 0.95 * stop - 0.85 * rising * strong, 0, 6)[18:-30:6]


def infer(sample, query, labels):
    estimate = steering(sample[0], query[0], labels[:, 0])
    left = countersteer(estimate, query[0], query[2])
    difference = triggers(query[0], query[1])
    return dict(curve=np.column_stack((left, difference)).round(6).tolist())


def solve(folder):
    cv2.setNumThreads(2)
    demo = json.loads((folder / "demo.json").read_bytes())
    sample = observe(folder / "sample_chain.mp4")
    query = observe(folder / "chain.mp4")
    return infer(sample, query, np.array(demo["raw"]))


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    answer = solve(folder)
    (folder / "answer.json").write_text(json.dumps(answer, allow_nan=False) + "\n", "ascii")
