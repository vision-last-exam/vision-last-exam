"""Image-only controls and the independent scoring comparison. Run from the task root."""
import importlib.util
import json
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("compute", root / "solution" / "compute.py")
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)
cv = c.cv


def terrain(coords, h, j=8):
    return np.stack([c.project(np.linalg.inv(h[j]) @ z, np.asarray(p)[None])[0]
                     for p, z in zip(coords, h)])


def peak(a):
    return np.array([np.unravel_index(f.argmax(), f.shape)[::-1] for f in a])


def simple_flow(a, first, size):
    p = [first]
    for x, y in zip(a, a[1:]):
        new, ok, _ = cv.calcOpticalFlowPyrLK(c.texture(x), c.texture(y),
                                            np.float32(p[-1])[None], None,
                                            winSize=(size, size))
        p.append(new[0] if bool(ok[0, 0]) else p[-1])
    return p


def refined(marks, residual, radius):
    out = []
    for (x, y), frame in zip(marks, residual):
        patch = frame[y-radius:y+radius+1, x-radius:x+radius+1]
        weights = np.maximum(0, patch * np.sign(frame[y, x]))
        coords = np.indices(weights.shape)[::-1] - radius
        out.append([x, y] + (coords * weights).sum(axis=(1, 2)) / weights.sum())
    return np.array(out)


def run(a):
    h = c.register(a)
    d = c.changes(a, h)
    y, marks, ranks = c.track(d, h)
    models = c.knots()
    times, rms = c.profile(y, models)
    def estimate(x):
        return c.profile(x, models)[0].round(3).tolist()
    naive = {"brightest": peak(a), "darkest": peak(-a), "largest_absolute_change": peak(abs(d)),
             "largest_positive_change": peak(d),
             "strongest_local_change": np.stack([c.peaks(s)[0][0] for s in d])}
    for size in (9, 15, 21, 31):
        naive[f"LK_given_first_{size}"] = simple_flow(a, marks[0], size)
    baselines = {k: estimate(terrain(v, h)) for k, v in naive.items()}
    ablate = {"both_signs": estimate(c.track(d, h, dark=1)[0]),
              "straight_flights": c.profile(y, c.knots(curve=False))[0].round(3).tolist()}
    cues = {"negative_weight": {}, "reference": {}, "registration": {}, "flow_window": {}}
    for w in (.125, .25, .4, .5, .75):
        cues["negative_weight"][str(w)] = estimate(c.track(d, h, dark=w)[0])
    for j in (0, 4, 8, 12, 16):
        cues["reference"][str(j)] = estimate(terrain(marks, h, j))
    for s in (.7, .75, .85):
        z = c.register(a, ratio=s)
        cues["registration"][str(s)] = estimate(c.track(c.changes(a, z), z)[0])
    for w in (21, 27, 35, 41):
        cues["flow_window"][str(w)] = estimate(c.track(c.changes(a, h, window=w), h)[0])
    cues["centroid"] = {str(r): estimate(terrain(refined(marks, d, r), h)) for r in (1, 2, 3)}
    # QR leverage gives the cost of each hypothesis after removing a single observation.
    grid, q = models
    residual = y - q @ (q.transpose(0, 2, 1) @ y)
    loss = np.sum(residual**2, axis=2)
    lev = np.sum(q**2, axis=2)
    cost = loss.sum(1, keepdims=True) - loss / np.maximum(1e-10, 1-lev)
    cost[lev >= 1-1e-10] = np.inf
    loo = grid[cost.argmin(axis=0)]
    # Pixel rounding sensitivity conditional on the selected integer peaks.
    rng = np.random.default_rng(20261003)
    jitter = []
    for _ in range(80):
        p = marks + rng.uniform(-.5, .5, marks.shape)
        jitter.append(estimate(terrain(p, h)))
    qtl = np.percentile(jitter, [5, 50, 95], axis=0)
    return dict(source_pixels_xy=marks.tolist(), local_ranks_1_based=(ranks+1).tolist(),
                registered_xy=y.round(3).tolist(), timings_s=times.round(3).tolist(),
                rms_px_per_axis=round(float(rms.min()), 4), peak_baselines=baselines, ablations=ablate,
                perturbations=cues, leave_one_position_out_s=loo.round(3).tolist(),
                pixel_jitter_p05_p50_p95_s=qtl.round(3).tolist()), (grid, rms)


def compare(details, profile, gold):
    t, err = profile
    out = np.any(abs(t-gold) > 8, axis=1)
    details["best_outside_tolerance_rms_per_axis"] = round(float(err[out].min()), 4)
    for key in ("peak_baselines", "ablations"):
        details[key+"_successes"] = [k for k, p in details[key].items() if np.max(abs(gold-p)) <= 8]
    for k, values in details["perturbations"].items():
        details[k+"_passes"] = sum(int(np.max(abs(gold-p)) <= 8) for p in values.values())
    details["leave_one_out_passes"] = int(np.sum(np.max(abs(gold-details["leave_one_position_out_s"]), axis=1) <= 8))
    return details


if __name__ == "__main__":
    result = run(c.photos(root / "environment/assets"))
    ref = np.asarray(json.loads((root / "tests/gt.json").read_text())["seconds"])
    print(json.dumps(compare(*result, ref), indent=2))
