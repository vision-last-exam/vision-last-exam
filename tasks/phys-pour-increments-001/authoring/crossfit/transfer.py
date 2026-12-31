"""Reproduce all metrology trials without reading the verifier or labels."""

import json
import sys
from pathlib import Path

import av
import independent
import numpy as np
from scipy.io.wavfile import read

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "solution"))
import acoustic  # noqa: E402
import baseline_ridge  # noqa: E402
import baseline_vision  # noqa: E402
import ridge  # noqa: E402
import vision  # noqa: E402
from unmix import recover  # noqa: E402


import stack  # noqa: E402
from consensus import consensus  # noqa: E402


def transfer(video, refs, probes):
    w = stack.weights(video[:20], refs)
    print("Pair-LOO stacking weights", w)
    scale = np.pi * 3.25**2 / 10

    def curve(est, detector):
        heights = np.array([est(v) for v in video])
        f = np.array([detector(x) for x in np.vstack([refs, probes])])
        h = (500 / f) ** 2
        model = np.polyfit(h[:20], heights[:20], 1)
        return (heights[20:] - np.polyval(model, h[20:])) * scale

    old = curve(baseline_vision.estimate, baseline_ridge.ridge)
    moving = curve(vision.estimate, ridge.ridge)
    levels = np.array([vision.estimate(v) for v in video])
    result = dict(legacy=old, centroid=moving, average=(old + moving) / 2)
    for name, suppress in [("texture", False), ("robust", True)]:

        def pairs(xs):
            return [acoustic.features(x, suppress=suppress) for x in xs]

        later = acoustic.fit_predict(pairs(refs), levels[:20], pairs(probes))
        result[name] = (levels[20:] - later) * scale
    result["independent"] = independent.estimate(video, refs, probes)
    models = np.column_stack([old, moving, result["independent"]])
    result["stack"] = models @ w
    answers = [
        {f"q{i:02d}": round(float(v), 3) for i, v in enumerate(m)} for m in models.T
    ]
    result["consensus"] = np.array(list(consensus(*answers).values()))
    return result


if __name__ == "__main__":
    root = ROOT / "environment/assets"
    with av.open(str(root / "optics.avi")) as src:
        frames = np.stack([f.to_ndarray(format="gray") for f in src.decode(video=0)])
    refs = read(root / "reference.wav")[1].reshape(20, -1)
    waves = recover(read(root / "array.wav")[1])
    for tag, delta in transfer(frames.reshape(32, 43, 160, 64), refs, waves).items():
        ans = {f"q{i:02d}": round(float(v), 3) for i, v in enumerate(delta)}
        dst = Path(sys.argv[1]) / tag
        dst.mkdir(parents=True, exist_ok=True)
        (dst / "answer.json").write_text(json.dumps(ans, allow_nan=False) + "\n")
