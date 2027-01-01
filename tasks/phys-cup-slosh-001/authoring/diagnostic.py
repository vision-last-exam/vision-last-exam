"""Run from the task root. No selection or model fitting uses the source labels."""
import json
import math
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.special import jnp_zeros

here = Path(__file__).resolve().parent
assets = here.parent / "environment" / "assets"
sys.path.insert(0, str(here.parent / "solution"))
import compute as model

truth = json.loads((here.parent / "tests" / "gt.json").read_text(encoding="utf-8"))
cv.setNumThreads(1)


def accuracy(ids, selected):
    ans = model.answer(ids, selected)
    return sum(truth[k] == value for k, value in ans.items())


def describe(ids, costs):
    solution, optimum = model.match(costs)
    other, second = min((model.match(costs, edge) for edge in solution), key=lambda x: x[1])
    best, alt = (model.answer(ids, s) for s in (solution, other))
    left, right, commands = ids
    local = []
    for i, surface in enumerate(costs):
        j, k = np.unravel_index(surface.argmin(), surface.shape)
        local.append(truth[left[i]] == truth[right[j]] == commands[k])
    return dict(correct=accuracy(ids, solution), independent_complete_trips=sum(local),
                optimum=round(optimum, 7), runner_up=round(second, 7),
                gap=round(second - optimum, 7),
                changes={k: [best[k], alt[k]] for k in sorted(best) if best[k] != alt[k]})


def simultaneous(ids, obs, wave):
    # The previous solution expected simultaneous frames. Give it linear interpolation
    # at each of the two possible common clocks, omitting the end without a bracket.
    left, right = obs[0]
    scores = {}
    for bank in (0, 1):
        if bank == 0:
            a = left[:, 1:]
            b = (right[:, :-1] + right[:, 1:]) / 2
            aligned = wave[..., 2::2]
        else:
            a = (left[:, :-1] + left[:, 1:]) / 2
            b = right[:, :-1]
            aligned = wave[..., 1:-1:2]
        e = a[:, None, None] - np.clip(model.project(aligned, -.5), -10, 34)
        f = b[:, None, None] - np.clip(model.project(aligned, .5), -10, 34)
        prior = model.adjacent(e, f).min(-1) / 11
        scores["LR"[bank]] = accuracy(ids, model.match(prior)[0])
    return scores


def five_modes(tracks):
    # An independent integration with five free-surface modes for a 50 mm cylinder.
    step, g, radius, depth = .001, 9.81, .05, .07
    t = np.arange(0., 6.51, step)
    drive = np.array([[np.interp(t, p[:, 0], x, right=0.) for x in p[:, 1:].T]
                      for p in tracks]).transpose(2, 0, 1)
    roots = jnp_zeros(1, 5)
    omega = np.sqrt(g*roots/radius * np.tanh(roots*depth/radius))[:, None, None]
    gain = (2000*radius / (roots**2 - 1) / g)[:, None, None]
    pos = np.zeros((5, len(tracks), 2))
    vel = np.zeros_like(pos)
    sample = np.zeros((len(t), len(tracks), 2))
    for i, accel in enumerate(drive):
        load = 1 + accel[:, 2:] / g
        vel -= step * (2*.012*omega*vel + omega**2*(load*pos + gain*accel[:, :2]))
        pos += step*vel
        sample[i] = pos.sum(0)
    ticks = np.arange(156)*1001/24000
    wave = np.array([[np.interp(ticks, t, c) for c in trial]
                     for trial in sample.transpose(1, 2, 0)])
    return np.lib.stride_tricks.sliding_window_view(wave, 24, axis=2).swapaxes(1, 2)


def simple(ids, images):
    # Only the L-R pairing subproblem. Test both correlation signs and absolute value.
    gray = images[..., :2].mean(-1)
    result = {}
    for level in (70, 90, 110, 130, 150):
        area = (gray < level).mean((-1, -2))
        v = area - area.mean(-1, keepdims=True)
        v /= np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))
        matrix = v[0] @ v[1].T
        result[str(level)] = []
        for cost in (-matrix, matrix, -abs(matrix)):
            i, j = linear_sum_assignment(cost)
            result[str(level)].append(sum(truth[ids[0][a]] == truth[ids[1][b]] for a, b in zip(i, j)))
    return result


def report():
    *ids, images, tracks = model.load(assets)
    obs = model.observed(images)
    motion = model.predict(tracks)
    groups = {}
    for name, tr in zip(ids[2], tracks):
        groups.setdefault(tr[:, :3].tobytes(), []).append(name)
    def hits(c):
        return accuracy(ids, model.match(c)[0])
    h, s = model.losses(obs, motion)
    full = (h+s).min(-1)
    static = []
    for tr in tracks:
        a = np.stack([np.interp(np.arange(156)*1001/24000, tr[:, 0], v, right=0.) for v in tr[:, 1:].T])
        static.append(-42 * a[:2] / (9.81+a[2]))
    direct = np.lib.stride_tricks.sliding_window_view(np.array(static), 24, axis=2).swapaxes(1, 2)
    no_vertical = model.costs(obs, model.predict(tracks, vertical=False))
    shared = [names for names in groups.values() if len(names) > 1]
    for group in shared:
        first = no_vertical[..., ids[2].index(group[0])]
        assert all(np.array_equal(first, no_vertical[..., ids[2].index(key)]) for key in group)
    tied = math.prod(math.factorial(len(group)) for group in shared)
    controls = dict(heights_only=hits(h.min(-1)), local_rises_only=hits(s.min(-1)),
                    independent_clocks_for_height_and_rise=hits(h.min(-1) + s.min(-1)),
                    no_vertical_drive=hits(no_vertical),
                    instantaneous_tilt=hits(model.costs(obs, direct)))
    multi = five_modes(tracks)
    assert multi.shape == direct.shape == motion.shape
    h5, s5 = model.losses(obs, multi)
    full5 = (h5+s5).min(-1)
    return dict(
        identical_xy=shared, minimum_tied_assignments_without_z=tied,
        area_correlation_pos_neg_abs_pairs=simple(ids, images),
        old_model_interpolated_at=simultaneous(ids, obs, motion),
        controls_correct_strips=controls,
        reference=describe(ids, full),
        five_mode_check=dict(heights_only=hits(h5.min(-1)), local_rises_only=hits(s5.min(-1)),
                             joint=describe(ids, full5)))


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
