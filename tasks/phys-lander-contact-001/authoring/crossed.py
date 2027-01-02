"""Cross registration and subpixel readouts on the published image sequence."""
import json
from pathlib import Path
import numpy as np

from controls import c, refined, terrain

TASK = Path(__file__).resolve().parents[1]


def conditional_loss(times, obs):
    # Fixed candidate times. Refit every motion coefficient.
    a, b = np.asarray(times) / 32
    t = np.arange(17)
    d = t - a
    x = np.stack((np.ones_like(t), d, np.maximum(d, 0), np.maximum(t-b, 0),
                  np.minimum(d, 0)**2), axis=1)
    fit = x @ np.linalg.lstsq(x, obs, rcond=None)[0]
    return np.sqrt(np.mean((obs-fit)**2))


def measure(images):
    models = c.knots()
    grid, q = models
    trials = []
    for ratio in (0.70, 0.80, 0.85):
        h = c.register(images, ratio=ratio)
        for width in (21, 31, 41):
            delta = c.changes(images, h, window=width)
            _, marks, _ = c.track(delta, h)
            for radius in (1, 2, 3):
                xy = terrain(refined(marks, delta, radius), h)
                times, rms = c.profile(xy, models)
                trials.append((ratio, width, radius, xy, times, rms.min()))
    return trials, models


def summarize(trials, models, comparisons, key):
    grid, q = models
    points = np.stack([t[3] for t in trials])
    center = np.median(points, 0)
    timings = np.stack([r[4] for r in trials])
    best, _ = c.profile(center, models)
    eps = (q @ (q.transpose(0, 2, 1) @ center)) - center
    ss = np.sum(eps**2, axis=2)
    leverage = (q*q).sum(2)
    leave = ss.sum(1, keepdims=True) - ss / np.maximum(1e-10, 1-leverage)
    leave[leverage >= 1-1e-10] = np.inf
    loo = grid[leave.argmin(0)]
    rows = []
    for ratio, width, radius, obs, times, rms in trials:
        rows.append(dict(ratio=ratio, width=width, radius=radius,
                         times_s=times.round(3).tolist(), rms_px=round(float(rms), 5),
                         comparison_rms_px={n:round(float(conditional_loss(t, obs)),5)
                                            for n,t in comparisons.items()}))
    # The 27 fits share photons. This is a sensitivity envelope, not a sampling CI.
    return dict(designs=len(rows), passes=int((abs(timings-key)<=8).all(1).sum()),
                lower_s=timings.min(0).round(3).tolist(), upper_s=timings.max(0).round(3).tolist(),
                component_median_track_s=best.round(3).tolist(),
                component_median_loo_s=loo.round(3).tolist(),
                observations_per_frame_spread_px=np.sqrt(np.mean((points-center)**2,axis=(0,2))).round(4).tolist(),
                rows=rows)


if __name__ == '__main__':
    data, designs = measure(c.photos(TASK/'environment/assets'))
    fixed = {label: json.loads((TASK/'authoring'/filename).read_text())['seconds']
             for label,filename in [('first','visual.json'),('second','visual_repeat.json')]}
    key = np.array(json.loads((TASK/'tests/gt.json').read_text())['seconds'])
    print(json.dumps(summarize(data, designs, fixed, key), indent=2))
