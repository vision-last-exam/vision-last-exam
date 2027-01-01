"""Reassemble two interleaved water strips and the XYZ command for each ride."""
import json
import os
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp
from scipy.sparse import coo_matrix


def load(folder):
    def read_side(side):
        paths = sorted((folder / "strips").glob(side + "*.png"))
        sheets = np.array([cv.imread(str(f)) for f in paths])
        clips = sheets.reshape(len(paths), 2, 124, 6, 30, 3).transpose(0, 1, 3, 2, 4, 5)
        return [p.stem for p in paths], clips.reshape(len(paths), 12, 124, 30, 3)

    left, l = read_side("L")
    right, r = read_side("R")
    paths = sorted((folder / "motion").glob("*.csv"))
    tracks = [np.loadtxt(p, delimiter=",", skiprows=1) for p in paths]
    return left, right, [p.stem for p in paths], np.stack([l, r]), tracks


def measure(strips, level=110):
    # Find a bright-to-dark transition per column, with bounded influence for specular highlights.
    photo = strips[..., :2].mean(-1)
    edge = np.clip((photo - level) / 36, -1, 1).cumsum(-2).argmax(-2) + 1
    return np.median((96 - edge) / 2.8, axis=-1)


def mode(track, damping=.012, omega=18.9, vertical=True):
    # Integrate the two horizontal components. Vertical drive changes the restoring force.
    # This covers every command followed by a full second of free motion.
    ts = np.arange(156) * 1001 / 24000
    dt = .002
    t = np.arange(0., max(ts[-1], track[-1, 0]) + .003, dt)
    acc = np.stack([np.interp(t, track[:, 0], a, right=0.) for a in track[:, 1:].T], axis=1)
    pos = np.zeros((len(t), 2))
    vel = np.zeros(2)
    for j, (ax, ay, az) in enumerate(acc[:-1]):
        load = 1. + (az / 9.81 if vertical else 0.)
        drive = (42 / 9.81) * np.array([ax, ay])
        vel -= dt * (2*damping*omega*vel + omega**2 * (load*pos[j] + drive))
        pos[j+1] = pos[j] + dt*vel
    return np.stack([np.interp(ts, t, z) for z in pos.T], -1)


def predict(tracks, damping=.012, omega=18.9, vertical=True):
    signals = np.array([mode(t, damping, omega, vertical) for t in tracks])
    return np.lib.stride_tricks.sliding_window_view(signals, 24, axis=1)


def project(wave, u):
    """Upper envelope along a viewing chord at signed transverse radius u."""
    return np.sqrt(1 - u*u) * np.abs(wave[:, :, 0]) + u * wave[:, :, 1]


def observed(images, level=110):
    # Full height and rise across the centres of the first and last ten columns.
    a = measure(images[..., :10, :], level)
    b = measure(images[..., 20:, :], level)
    valid = (a > -9.5) & (b > -9.5) & (a < 33) & (b < 33)
    return measure(images, level), np.where(valid, b - a, np.nan)


def window_errors(obs, wave, bank):
    """Residuals for one strip, candidate command, clock offset and visible frame."""
    h, rise = obs
    u = (-.5, .5)[bank]
    dx = 10 / 144  # Ten resized pixels as a fraction of the cylinder radius.
    part = wave[..., bank::2]
    expected = np.clip(project(part, u), -10, 34)
    delta = project(part, u + dx) - project(part, u - dx)
    height_error = h[bank, :, None, None, :] - expected
    rise_error = rise[bank, :, None, None, :] - delta
    # A difference of two edge readings has about twice the error variance.
    loss = np.log1p((rise_error / np.sqrt(2))**2)
    return height_error, np.nan_to_num(loss).mean(-1)


def adjacent(left, right):
    # The model was already evaluated at the actual time of each exposure.
    # Compare errors at neighbouring ticks, allowing for common height bias.
    a, b = left[:, None], right[None]
    return (np.log1p(((b - a) / 3)**2) + np.log1p(((b + a) / 6)**2)).sum(-1)


def losses(obs, wave):
    assert wave.ndim == 4 and wave.shape[2:] == (2, 24)
    left, l_rise = window_errors(obs, wave, 0)
    right, r_rise = window_errors(obs, wave, 1)
    # 12 L-to-R and 11 R-to-L transitions, each spanning one camera tick.
    forward = adjacent(left, right)
    backward = adjacent(left[..., 1:], right[..., :-1])
    return (forward + backward) / 23, l_rise[:, None] + r_rise[None]


def costs(obs, wave):
    heights, slopes = losses(obs, wave)
    return (heights + slopes).min(-1)


def match(cost, forbidden=None):
    # Each triplet consumes exactly one left strip, right strip and command.
    n = len(cost)
    cells = np.indices(cost.shape).reshape(3, -1) + n * np.arange(3)[:, None]
    col = np.tile(np.arange(cost.size), 3)
    a = coo_matrix((np.ones(len(col)), (cells.ravel(), col)), shape=(3*n, cost.size)).tocsc()
    upper = np.ones_like(cost)
    if forbidden is not None:
        upper[forbidden] = 0
    fit = milp(cost.ravel(), integrality=1, bounds=Bounds(0, upper.ravel()),
               constraints=LinearConstraint(a, 1, 1), options={"mip_rel_gap": 0.})
    if not fit.success:
        raise RuntimeError(fit.message)
    return list(zip(*np.where(fit.x.reshape(cost.shape) > .5))), fit.fun


def answer(ids, selected):
    left, right, commands = ids
    return {strip: commands[k] for i, j, k in selected for strip in (left[i], right[j])}


def solve(folder):
    *ids, images, tracks = load(folder)
    selected, _ = match(costs(observed(images), predict(tracks)))
    return answer(ids, selected)


if __name__ == "__main__":
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (workspace / "answer.json").write_text(json.dumps(solve(workspace)), encoding="utf-8")
