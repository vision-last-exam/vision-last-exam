"""Teacher-forced tests of the measurement model, conditioning on successful calibration."""

import sys
import json
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
import recover as r  # noqa: E402

X, Y, W = r.observe(root / "environment/assets/dial.mkv")
q, g, h, _, wire = r.recover(X, Y, W)
key = json.loads((root / "tests/gt.json").read_bytes())["strokes"]
assert r.words(q) == key
times = np.flatnonzero((q[1:] != q[:-1]).any(axis=1)) + 1
a, y, w = r.design(X, Y, W)
a = a @ (r.toe(h[None], 30)[0] * g)
steps = r.transitions()[1:]
truth = np.where(steps < 0)[1].reshape(-1, 3) % 10

# Give each condition the already recovered state immediately before
# *each* edge and knowledge that a transition occurs. No propagation.
for name in ("intact", "audio_next_frame", "straight_wiring", "first_block"):
    predicted = []
    for t in times:
        i = t * 16 + np.arange(16)
        ax = a[i + 16] if name == "audio_next_frame" else a[i]
        order = np.arange(25) if name == "straight_wiring" else wire
        states = q[t - 1] * steps
        if name == "first_block":
            cost = r.score_frame(ax[:1], y[i[:1]], w[i[:1]], states, order)
        else:
            cost = r.rank(ax, y[i], w[i], states, order)
        predicted.append(truth[cost.argmin()])
    correct = np.array(predicted).ravel() == np.array(list(map(int, "".join(key))))
    print(
        name,
        int(correct.sum()),
        int(correct.reshape(-1, 3).all(1).sum()),
        int(correct.reshape(-1, 6).all(1).sum()),
        int(correct.all()),
        flush=True,
    )
    if name == "intact":
        assert correct.all()

# With the fitted instrument and the initial state, can the same
# 25 rows support a free-running scan without the true edge times?
state = q[0].copy()
all_steps = r.transitions()
path = [state]
for frame in range(1, len(q)):
    sl = slice(16 * frame, 16 * frame + 1)
    states = state * all_steps
    scores = r.score_frame(a[sl], y[sl], w[sl], states, wire)
    state = states[scores.argmin()]
    path.append(state)
print(
    "First-block free scan, frames with correct state",
    int(np.all(np.array(path) == q, axis=1).sum()),
    "of",
    len(q),
)
