"""Recover a complete return ledger from input.mp4 alone."""
import argparse
import json
from pathlib import Path

import cv2
import numpy as np
from scipy.optimize import least_squares, linear_sum_assignment
from scipy.spatial.distance import cdist


# Last approach frame to first departure frame, in 10 ms intervals.
DELAYS = np.array([10, 14, 18, 22, 26])
N = 32
INDEX = np.arange(N)


def read_video(path):
    capture = cv2.VideoCapture(str(path))
    images = []
    while True:
        ok, frame = capture.read()
        if not ok:
            break
        images.append(frame[:, :, 1].copy())
    capture.release()
    assert len(images) == 576
    return np.stack(images)


def measure(image):
    """Balance opposite edges even if one generates far more events."""
    y, x = np.where(image != 127)
    pixels = np.column_stack((x, y))
    polarity = image[y, x] > 127
    center = np.median(pixels, axis=0)
    for _ in range(2):
        inside = np.linalg.norm(pixels - center, axis=1) < 35
        lobes = [pixels[inside & (polarity == pol)] for pol in (False, True)]
        if min(map(len, lobes)) < 3:
            break
        center = np.mean([lobe.mean(axis=0) for lobe in lobes], axis=0)
    return center


def partition(data):
    # Both sets run from the inner edge outwards, in opposite time directions.
    clips = data.reshape(72, 8, *data.shape[1:])
    return clips[:N, ::-1], clips[N:]


def intercepts(sides, theta):
    # The denominator models depth compression. Fit separate constant velocities
    # in the corrected coordinates. The unknown rebound impulse need not be elastic.
    horizon, height, bend = theta
    origin = np.array([320., 220.])
    scale = horizon + origin[1]
    q = (sides - origin) * scale / (horizon + sides[..., 1:])
    design = np.column_stack([np.ones(8), np.arange(8)])
    coef = np.einsum("it,...tc->...ic", np.linalg.pinv(design), q)
    pos, vel = coef[..., 0, :], coef[..., 1, :]
    # The extrapolated branches intersect an effective turn locus. A small
    # quadratic term allows the apparent height to vary across the table.
    target = np.zeros_like(pos[..., 1])
    for _ in range(4):
        u = (target - pos[..., 1]) / vel[..., 1]
        end = pos + vel * u[..., None]
        column = origin[0] + end[..., 0] * scale / (scale - end[..., 1])
        row = height - bend * ((column - origin[0]) / 300) ** 2
        target = (row - origin[1]) * scale / (horizon + row)
    return -u, column


def project(a, b, theta):
    # A branch well beyond the left edge in a straight continuation has
    # encountered a side bank. Its lateral overshoot folds back into view.
    # Model the effective transfer and extra transit time with two parameters.
    t, x = intercepts(a, theta[:3])
    u, y = intercepts(b, theta[:3])
    bank = x < 0
    return t + theta[4] * bank, np.where(bank, -theta[3] * x, x), u, y, bank


def residuals(terms):
    t, x, u, y, bank = terms
    dx = x[:, None] - y
    dt = t[:, None, None] + u[None, :, None] - DELAYS
    return dx, dt, np.where(bank, 8., 4.)


def costs(terms):
    dx, dt, width = residuals(terms)
    return (dx / width[:, None])[:, :, None] ** 2 + (dt / .95) ** 2


def fit_from_seed(a, b, initial, starts=3):
    # A coarse search over perspective and apparent end position. Every
    # evaluation reselects durations and an injective matching, leaving eight
    # B fragments unused. No labeled pair or complete trajectory enters.
    grid = []
    for h in range(120, 641, 40):
        for height in range(200, 265, 3):
            theta = [h, height, 0., *initial]
            c = costs(project(a, b, theta)).min(axis=-1)
            grid.append((float(c[INDEX, match(c)].sum()), theta))

    def residual(theta, j, delay):
        t, x, u, y, bank = project(a, b, theta)
        return np.r_[(t + u[j] - delay) / .95, (x - y[j]) / np.where(bank, 8., 4.)]

    results = []
    for _, start in sorted(grid)[:starts]:
        theta = np.array(start)
        for _ in range(8):
            tensor = costs(project(a, b, theta))
            j = match(tensor.min(axis=-1))
            delay = DELAYS[tensor[INDEX, j].argmin(axis=-1)]
            updated = least_squares(residual, theta, args=(j, delay),
                                    bounds=([90, 180, -35, .1, -3],
                                            [930, 300, 35, 1, 5])).x
            change = np.linalg.norm(theta - updated)
            theta = updated
            if change < 1e-5:
                break
        c = costs(project(a, b, theta)).min(axis=-1)
        results.append((float(c[INDEX, match(c)].sum()), theta))
    return min(results, key=lambda pair: pair[0])


def calibrate(a, b):
    # Fit each side-wall response initialization independently. Score the
    # resulting distinct ledgers on the same set of visual observations.
    fits = []
    for transfer in (.2, .4, .6, .8):
        for extra_time in (-1., 0., 1., 2.):
            fits.append(fit_from_seed(a, b, (transfer, extra_time)))
    fits.sort(key=lambda pair: pair[0])
    best = fits[0][1]
    nominal = answer(project(a, b, best))
    other = [value for value, params in fits if answer(project(a, b, params)) != nominal]
    return best, {
        "seed_count": len(fits),
        "winner_count": len(fits) - len(other),
        "distinct_ledger_cost_gap_across_refits": min(other) - fits[0][0] if other else None,
        "refitted_costs": [v for v, _ in fits],
    }


def match(cost):
    return linear_sum_assignment(cost)[1]


def certificate(tensor):
    # Any different assignment omits at least one selected edge. Exhaustively
    # forbid each such edge and solve again. Also test unchanged assignments
    # with one different missing length.
    c = tensor.min(axis=-1)
    best = match(c)
    alternatives = []
    for i, b in enumerate(best):
        reduced = c.copy()
        reduced[i, b] = np.inf
        other = match(reduced)
        alternatives.append(float((c[INDEX, other] - c[INDEX, best]).sum()))
    options = np.sort(tensor[INDEX, best], axis=-1)
    gap = float(np.min(options[:, 1] - options[:, 0]))
    # For a competitor with k changed edges, a perturbation of absolute size e
    # on every cost can eat at most 2*k*e of the lead. Find the critical e.
    lo, hi = 0., min(alternatives)
    for _ in range(50):
        mid = (hi + lo) / 2
        penalized = c.copy()
        penalized[INDEX, best] += 2 * mid
        if np.array_equal(match(penalized), best):
            lo = mid
        else:
            hi = mid
    return {
        "optimal_cost": float(c[INDEX, best].sum()),
        "edge_exclusion_margins": alternatives,
        "runner_up_assignment_margin": min(alternatives),
        "runner_up_duration_margin_for_fixed_assignment": gap,
        "joint_margin": min(gap, min(alternatives)),
        "unique_for_independent_absolute_cost_changes_below": min(lo, gap / 2),
    }


def answer(terms, override=None):
    t, x, u, y, _ = terms
    tensor = costs(terms)
    b = match(tensor.min(axis=-1)) if override is None else override
    delay = DELAYS[tensor[INDEX, b].argmin(axis=-1)]
    # Equal-weight projection onto the selected total travel time.
    tick = (delay + t - u[b]) / 2
    column = (x + y[b]) / 2
    return pack(b, delay, tick, column)


def pack(b, delay, tick, column):
    ticks = np.clip(np.rint(tick), 1, delay - 1)
    cols = np.clip(np.floor(column + .5), 0, 639)
    return {"turns": np.column_stack([b + 1, delay - 1, ticks, cols]).astype(int).tolist()}


def feasibility_witness(terms):
    dx, dt, width = residuals(terms)
    allowed = (abs(dx)[..., None] <= 1.5 * width[:, None, None]) & (abs(dt) <= 1.1)
    count = int(allowed.sum())
    forced = []
    while len(forced) < N:
        single = np.flatnonzero(allowed.sum(axis=(1, 2)) == 1)
        if not single.size:
            break
        i = single[0]
        j, d = np.argwhere(allowed[i])[0]
        forced.append([int(i+1), int(j+1), int(DELAYS[d]-1)])
        allowed[i] = False
        allowed[:, j] = False
    report = {
        "column_agreement_bound_px_direct_bank": [6, 12],
        "duration_agreement_bound_ticks": 1.1,
        "candidate_triples_before_elimination": count,
        "forced_triples_A_B_gap_in_elimination_order": forced,
    }
    if len(forced) == N:
        b = np.array(sorted(forced))[:, 1] - 1
        report["largest_column_residual_px"] = float(abs(dx[INDEX, b]).max())
        report["largest_duration_residual_ticks"] = float(abs(dt[INDEX, b]).min(axis=1).max())
        report["same_assignment_as_weighted_fit"] = bool(
            np.array_equal(b, match(costs(terms).min(axis=-1))))
    return report


def solve(a, b):
    theta, seeds = calibrate(a, b)
    terms = project(a, b, theta)
    t, x, u, y, bank = terms
    result = answer(terms)
    tensor = costs(terms)
    audit = certificate(tensor)
    audit["multiple_start_check"] = seeds
    audit["feasibility"] = feasibility_witness(terms)
    audit["parameters"] = theta.tolist()
    audit["banks_one_based"] = (np.flatnonzero(bank) + 1).tolist()
    rows = np.array(result["turns"])
    j = rows[:, 0] - 1
    residual = t + u[j] - rows[:, 1] - 1
    audit["largest_duration_residual_ticks"] = float(np.max(abs(residual)))
    audit["minimum_distance_to_duration_boundary_ticks"] = 2 - float(np.max(abs(residual)))
    audit["sensitivity"] = []
    for dh in [-10, 10]:
        for dy in [-.5, .5]:
            moved = project(a, b, theta + [dh, dy, 0, 0, 0])
            candidate = np.array(answer(moved)["turns"])
            audit["sensitivity"].append({
                "horizon_delta": dh, "height_delta": dy,
                "assignment_margin": certificate(costs(moved))["runner_up_assignment_margin"],
                "max_absolute_change_per_column": abs(candidate - rows).max(axis=0).tolist(),
            })
    return result, audit


def polynomial(a_tracks, b_tracks, degree, h):
    """Joint search over both branches and every legal integer turn and span."""
    fit = np.linalg.pinv(np.vander(np.arange(8), degree + 1))
    predictor = np.vander(-np.arange(27), degree + 1) @ fit
    incoming = predictor @ a_tracks
    outgoing = predictor @ b_tracks
    best = np.full((N, len(b_tracks)), np.inf)
    values = np.zeros((*best.shape, 3))
    for delay in DELAYS:
        for tick in range(1, delay):
            a = incoming[:, tick, None]
            b = outgoing[None, :, delay-tick]
            error = ((a - b) ** 2).sum(axis=-1) + (a[..., 1]-h)**2 + (b[..., 1]-h)**2
            improved = error < best
            values[..., 0][improved] = delay
            values[..., 1][improved] = tick
            values[..., 2][improved] = ((a[..., 0] + b[..., 0]) / 2)[improved]
            best[improved] = error[improved]
    b = match(best)
    return pack(b, *values[INDEX, b].T)


def hough_center(frame):
    binary = (frame != 127).astype(np.uint8) * 255
    hits = cv2.HoughCircles(cv2.GaussianBlur(binary, (5, 5), 1), cv2.HOUGH_GRADIENT,
                            1.2, 24, param1=70, param2=11, minRadius=6, maxRadius=28)
    if hits is not None:
        return hits.reshape(-1, 3)[0, :2]
    return np.array(np.where(binary)).mean(axis=1)[::-1]


def hough_line(clip):
    mask = np.any(clip != 127, axis=0).astype(np.uint8) * 255
    lines = cv2.HoughLinesP(cv2.Canny(mask, 50, 100), 1, np.pi / 180,
                            threshold=15, minLineLength=20, maxLineGap=10)
    if lines is None:
        return np.array([0, 0, 0])
    p = lines.reshape(-1, 2, 2)
    v = p[:, 1] - p[:, 0]
    j = np.linalg.norm(v, axis=1).argmax()
    return np.r_[p[j].mean(axis=0), np.linalg.norm(v[j])]


def flow_signature(clip):
    pieces = []
    # A bounding rectangle only saves work on the inactive part of the sensor.
    for before, after in zip(clip[:5], clip[1:6]):
        y, x = np.where(before != 127)
        cx, cy = int(np.median(x)), int(np.median(y))
        roi = np.s_[max(0, cy-50):cy+50, max(0, cx-50):cx+50]
        field = cv2.calcOpticalFlowFarneback(before[roi], after[roi], None,
                                            .5, 3, 15, 3, 5, 1.2, 0)
        pieces.append(np.median(field[before[roi] != 127], axis=0))
    return np.abs(pieces).ravel()


def controls(frames, a, b, theta):
    terms = project(a, b, theta)
    approaches, departures = partition(frames)
    yield "linear", polynomial(a, b, 1, theta[1])
    yield "quadratic", polynomial(a, b, 2, theta[1])
    center = np.array([np.array(np.where(f != 127)).mean(axis=1)[::-1] for f in frames])
    yield "centroid_linear", polynomial(*partition(center), 1, theta[1])
    circles = np.array([hough_center(f) for f in frames])
    yield "hough_circles", polynomial(*partition(circles), 1, theta[1])
    # Provide all fitted perspective parameters but omit bank mechanics.
    simple = (*intercepts(a, theta[:3]), *intercepts(b, theta[:3]), np.zeros(N, bool))
    yield "perspective_without_banks", answer(simple)
    # Matching-only controls receive the full position and time estimator.
    yield "random", answer(terms, np.random.default_rng(179).permutation(len(b))[:N])
    for name, feature in [
        ("endpoint_centroid", lambda c: np.array(np.where(c[0] != 127)).mean(axis=1)),
        ("hough_lines", hough_line),
        ("optical_flow", flow_signature),
        ("frame_differences", lambda c: np.abs(np.diff(c.astype(float), axis=0)).sum(axis=(1, 2))),
        ("event_energy", lambda c: np.count_nonzero(c != 127, axis=(1, 2))),
    ]:
        left, right = ([feature(c) for c in group] for group in (approaches, departures))
        yield name, answer(terms, match(cdist(left, right)))


def write(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets", type=Path, default=Path("environment/assets"))
    parser.add_argument("--out", type=Path, default=Path("answer.json"))
    parser.add_argument("--audit", type=Path)
    parser.add_argument("--controls", type=Path)
    parser.add_argument("--ablation", type=Path)
    args = parser.parse_args()
    cv2.setNumThreads(1)
    images = read_video(args.assets / "input.mp4")
    a, b = partition(np.array([measure(im) for im in images]))
    prediction, diagnostics = solve(a, b)
    write(args.out, prediction)
    if args.audit:
        write(args.audit, diagnostics)
    if args.ablation:
        # Change the point detector alone, retaining the full calibrated model.
        centroids = [np.array(np.where(f != 127)).mean(axis=1)[::-1] for f in images]
        ca, cb = partition(np.array(centroids))
        write(args.ablation, answer(project(ca, cb, calibrate(ca, cb)[0])))
    if args.controls:
        args.controls.mkdir(parents=True, exist_ok=True)
        for method, pred in controls(images, a, b, diagnostics["parameters"]):
            write(args.controls / (method + ".json"), pred)
