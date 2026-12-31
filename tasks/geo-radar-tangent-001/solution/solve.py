"""Recover a nominal tangent line from unlabelled traverses and circular B-scans.

Run python -IB portable.py WORKSPACE. Only the 33 named PNGs are read.
The output contains the full fitted assignment and a conditional score margin.
"""
import os

# Keep the many small matrix products from spawning competing worker pools.
for name in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[name] = "1"

import json
from pathlib import Path
import sys
import time

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.optimize import linear_sum_assignment
from scipy.sparse import csr_matrix

CENTER = 180
RADII = np.arange(30, CENTER + 1, 15)
GRID = np.r_[0:151:15, 210:361:15]
PITCH = 0.508  # nominal encoder centimetres per trace
N = 180  # azimuth grid, one bin every two degrees
ANG = np.arange(N)
PHI = ANG * 2 * np.pi / N
L = np.arange(len(GRID))
R = np.arange(len(RADII))


def load(workspace):
    def read(name):
        with Image.open(workspace / name) as im:
            return np.array(im, dtype=np.float32).T.copy() - 32768

    straight = np.stack([read(f"Y{i+1:02d}.png") for i in L])
    rings = [read(f"R{radius:03d}.png") for radius in RADII]
    return straight, rings


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-5)


def closure(a, radius):
    # The antenna crosses the initial sector again after one turn. Locate
    # the lag that maximises waveform agreement over all overlapping traces.
    z = gaussian_filter(a[:, 50:], (3, 1.5))
    z = unit(z - np.median(z, axis=0))
    n = len(z)
    lo = max(n // 2, int(0.65 * 2 * np.pi * radius / PITCH))
    lags = np.arange(lo, n - 1)
    scores = [np.einsum("ij,ij->", z[d:], z[:-d]) / (n - d) for d in lags]
    j = int(np.argmax(scores))
    return int(lags[j]), float(scores[j])


def to_straight(t):
    # Undo the two removed control slots, match physical flight time, then
    # remove the two slots in the straight recording's time base.
    return (t + 2) * (16 / 17) - 2


def estimate_delay(straight, rings):
    # Early returns shared by many traces provide a timing reference. Use
    # the median of per-ring estimates to limit the impact of strong roots.
    ref = straight.mean(axis=(0, 1), dtype=np.float64)
    t = np.arange(10, 6 * 512 // 16)
    delays = np.arange(-20, 21)
    y = np.interp(to_straight(t) + delays[:, None], np.arange(len(ref)), ref)
    a = np.stack([v.mean(axis=0, dtype=np.float64)[t] for v in rings])
    sim = unit(a - a.mean(axis=1, keepdims=True)) @ unit(y - y.mean(axis=1, keepdims=True)).T
    offsets = delays[sim.argmax(axis=1)]
    return float(np.median(offsets)), offsets.tolist()


def features(straight, rings, delay, lo, hi, width, hard):
    # Sample the same fast-time instants in both scan types. Suppress the
    # stationary background then bound strong amplitudes by soft polarity.
    t = np.arange(lo, hi, 4)
    u = to_straight(t) + delay
    ix = np.floor(u).astype(int)
    w = (u - ix).astype(np.float32)

    def encode(a, ring):
        v = gaussian_filter(a, (width, 1.5))
        z = v[:, t] if ring else v[:, ix] * (1 - w) + v[:, ix + 1] * w
        z -= np.median(z, axis=0)
        if hard:
            return np.sign(z) / np.sqrt(np.float32(len(t)))
        return unit(np.tanh(z / np.maximum(1.0, z.std(axis=0))))

    return (np.stack([encode(a, False) for a in straight]),
            [encode(a, True) for a in rings])


def neighbours(turns, strength):
    # Neighbouring loops often see the same reflectors. Circular cross-
    # correlation estimates relative starting angles. A broad penalty for
    # large jumps allows individual wheel starts to depart from the ray.
    spectrum = np.fft.rfft(turns, axis=1)
    cross = (spectrum[:-1].conj() * spectrum[1:]).sum(axis=2)
    agreement = np.fft.irfft(cross, n=N, axis=1) / N
    distance = np.minimum(ANG, N - ANG) * 360 / N
    cost = 0.045 * np.log1p((distance / 10) ** 2)
    lag = (ANG[None, :] - ANG[:, None]) % N
    return (agreement - cost)[:, lag] * strength / (len(R) - 1)


def path(single, edge):
    # Each pair term involves only consecutive radii, so a chain dynamic
    # program gives the best 11 starting angles at fixed line assignment.
    prev = single[0]
    back = []
    for row, coupling in zip(single[1:], edge):
        value = prev[:, None] + coupling
        back.append(value.argmax(0))
        prev = value.max(0) + row
    ids = [int(prev.argmax())]
    for b in reversed(back):
        ids.append(int(b[ids[-1]]))
    return float(prev.max()), np.array(ids[::-1])


def assign(scores):
    p = linear_sum_assignment(scores, maximize=True)[1]
    return float(scores[L, p].mean()), p


def orient(votes, edge, angles):
    # Alternate exact conditional steps. Their combination is a local fit.
    previous = None
    for _ in range(12):
        _, p = assign(votes[R, angles].sum(0))
        if np.array_equal(previous, p):
            break
        score, angles = path(votes[:, :, L, p].mean(2), edge)
        previous = p
    return score, angles, p


def normalisation(weight):
    # Partially correct for unequal sampled arc lengths near the tangencies.
    area = weight.sum(axis=0)
    avg = area.mean(axis=-1, keepdims=True)
    return np.sqrt(np.maximum(area, 0.08 * avg) * avg)


def similarities(y, turns, geo, sd):
    # Clockwise travel makes the trace index proportional to start - angle.
    # For each angular sector, sample the x position on every straight line
    # and weight candidate y coordinates by distance to that sector.
    scale, middle, y0, radial = geo
    sector = (ANG[:, None] - ANG[None, :]) % N
    blocks, weights = [], []
    for radius, ring in zip(RADII, turns):
        x = (radius + radial) * np.cos(PHI)
        yc = y0 + (radius + radial) * np.sin(PHI)
        col = np.rint(middle + scale * x).astype(int).clip(0, y.shape[1] - 1)
        corr = (y[:, col] @ ring.T)[:, ANG[None, :], sector]
        w = np.exp(-0.5 * ((yc[:, None] - GRID) / sd) ** 2).astype("f") * radius
        blocks.append((corr @ w).transpose(1, 0, 2))
        weights.append(w)
    return np.stack(blocks) / normalisation(np.vstack(weights))


def calibrate(y, turns, angles, sd):
    # For fixed angles, jointly search travel scale, centre column, y
    # registration and radial bias. These are effective corrections in the
    # radar image, not changes to the nominal survey coordinates.
    target = turns[R[:, None], (angles[:, None] - ANG) % N].reshape(-1, y.shape[-1])
    # Cache all direction-compatible waveform comparisons for this pass.
    # Each hypothesis then selects one column per sector on every line.
    table = (target @ y.reshape(-1, y.shape[-1]).T).reshape(len(target), len(L), -1)
    table = np.ascontiguousarray(table.transpose(0, 2, 1))
    centres = CENTER + np.arange(-25, 26, 2.5)
    mid = int(round((y.shape[1] - 1) / 20)) * 10
    maximum = (y.shape[1] - 1) / (2 * CENTER)
    scales = np.arange(np.ceil(0.83 / PITCH * 20), np.floor(maximum * 20) + 1) / 20
    # All centre offsets share the same family of relative y distances.
    # Store one kernel per unique distance and apply the geometric support
    # normalisation separately to each candidate centre.
    offsets, lut = np.unique(GRID[None, :] - centres[:, None], return_inverse=True)
    lut = lut.reshape(len(centres), len(GRID))
    cols = np.arange(mid - 40, mid + 41, 10)
    cc = np.repeat(cols, len(scales))
    ss = np.tile(scales, len(cols))
    count = 0
    best = -np.inf
    for radial in range(-20, 21, 5):
        x = ((RADII + radial)[:, None] * np.cos(PHI)).ravel()
        yc = ((RADII + radial)[:, None] * np.sin(PHI)).ravel()
        dy = yc[:, None] - offsets
        w = np.exp(-0.5 * (dy / sd) ** 2).astype("f")
        w *= np.repeat(RADII, N)[:, None]
        area = w.sum(0)[lut]
        avg = area.mean(1, keepdims=True)
        norm = np.sqrt(np.maximum(area, 0.08 * avg) * avg)
        # Ignore Gaussian tails at less than the square of float32 epsilon.
        w[w < np.finfo("f").eps ** 2] = 0
        ix = np.rint(cc + ss * x[:, None]).astype(int).clip(0, table.shape[1] - 1)
        votes = table[np.arange(len(x))[:, None], ix].reshape(len(x), -1)
        sums = csr_matrix(w.T) @ votes
        matrices = sums.reshape(len(offsets), len(cc), len(L))[lut].transpose(2, 0, 3, 1)
        matrices /= norm[None, :, None, :]
        for column, scale, block in zip(cc, ss, matrices):
            for yc0, matrix in zip(centres, block):
                score, _ = assign(matrix)
                count += 1
                if score > best:
                    best = score
                    geo = (float(scale), int(column), float(yc0), radial)
    return geo, count


def solve(workspace, lo=50, hi=350, width=5, sd=7, strength=0.4,
          perturb_delay=0, hard=False):
    tic = time.perf_counter()
    straight, rings = load(workspace)
    closing = [closure(a, r) for a, r in zip(rings, RADII)]
    delay, offsets = estimate_delay(straight, rings)
    delay += perturb_delay
    y, z = features(straight, rings, delay, lo, hi, width, hard)
    turns = np.stack([a[np.rint(ANG * period / N).astype(int)]
                      for a, (period, _) in zip(z, closing)])
    edge = neighbours(turns, strength)
    # The relative angular path has a free common rotation. Test all 180
    # rotations under the nominal odometer before updating the geometry.
    _, rel = path(np.zeros((len(R), N)), edge)
    nominal = (1 / PITCH, (y.shape[1] - 1) / 2, CENTER, 0)
    votes = similarities(y, turns, nominal, sd)
    _, angles, _ = max((orient(votes, edge, (rel + j) % N) for j in ANG),
                       key=lambda fit: fit[0])
    steps = []
    for _ in range(4):
        old = angles
        geo, count = calibrate(y, turns, angles, sd)
        votes = similarities(y, turns, geo, sd)
        score, angles, p = orient(votes, edge, angles)
        steps.append(dict(score=score, geometry=list(geo), transforms=count,
                          starting_deg=(angles * 360 / N).tolist(), y_cm=GRID[p].tolist()))
        if np.array_equal(old, angles):
            break
    # The tangent is defined by the survey, independently of the effective
    # wheel/antenna calibration. Query it only after fitting all 22 lines.
    query = CENTER + 105
    line = int(np.flatnonzero(GRID[p] == query)[0])
    matrix = votes[R, angles].sum(0)
    optimum, _ = assign(matrix)
    matrix[line, p[line]] = -np.inf
    second, competitor = assign(matrix)
    return dict(line=line + 1, y_cm=GRID[p].tolist(), score=score,
                conditional_margin=optimum - second,
                alternative_line=int(np.flatnonzero(GRID[competitor] == query)[0]) + 1,
                geometry=dict(traces_per_cm=geo[0], centre_column=geo[1],
                              centre_y_cm=geo[2], radial_bias_cm=geo[3],
                              starting_deg=(angles * 360 / N).tolist(),
                              periods=[d for d, _ in closing],
                              closure_correlations=[v for _, v in closing],
                              timing_offset=delay, per_ring_offsets=offsets),
                steps=steps, seconds=time.perf_counter() - tic)


if __name__ == "__main__":
    directory = Path(sys.argv[1])
    result = solve(directory)
    (directory / "answer.json").write_text(
        json.dumps({"line": result["line"]}) + "\n", encoding="utf8")
    print(json.dumps(result))
