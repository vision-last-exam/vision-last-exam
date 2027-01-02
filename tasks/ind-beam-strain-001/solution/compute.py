"""Audit the two-tone strain waveform using only optical samples and camera geometry."""
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
from numpy.polynomial.polynomial import polyvander2d

BETA = np.array([1.875104, 4.694091])
F = np.array([8.2, 51.5])
L = .315


def shapes(x, curvature=False, length=L):
    """Clamped-free transverse motion and its second spatial derivative."""
    b = BETA[:, None]
    q = x[None, :]*b/length
    d = (np.cosh(b)+np.cos(b))/(np.sinh(b)+np.sin(b))
    if curvature:
        return (.5*(b/length)**2 *
                (np.cosh(q)+np.cos(q)-d*(np.sinh(q)+np.sin(q))))
    return .5*(np.cosh(q)-np.cos(q)-d*(np.sinh(q)-np.sin(q)))


def read(root):
    with open(root/'optics.json', encoding='utf-8') as f:
        geom = json.load(f)
    matrix = np.stack((geom['x'], geom['y']), axis=-1).reshape(28, 2)
    frames = []
    for i in range(10):
        sheet = np.asarray(Image.open(root/f'E{i:02d}.png'))
        frames.append(sheet.reshape(10, 48, 10, 240, 3)
                      .transpose(0, 2, 1, 3, 4).reshape(100, 48, 240, 3))
    return np.concatenate(frames), matrix


def points(data, channel=0, phase=.5):
    frames, optics = data
    j, r, c = np.nonzero(frames[:, :, :, channel])
    x, y = (polyvander2d((c-120)/120, (r-24)/24, (6, 3)) @ optics * .001).T
    return (j+phase)/2000, x, y


def basis(t):
    angle = 2*np.pi*t[:, None]*F
    return np.stack([np.cos(angle), np.sin(angle)], axis=-1)


def estimate(events, huber=.0015, xmin=0., length=L, rounds=4):
    t, x, y = events
    keep = (x >= xmin) & (x <= length) & (abs(y) < .021)
    t, x, y = t[keep], x[keep], y[keep]
    # All times and both modes share one stationary edge profile.
    dynamic = (shapes(x, length=length).T[:, :, None] * basis(t)).reshape(-1, 4)
    design = np.column_stack((np.ones(len(t)), x, x*x, x**3, dynamic))
    w = np.ones(len(t))
    for _ in range(rounds):
        q = design.T*w
        coeff = np.linalg.solve(q@design, q@y)
        w = np.minimum(1., huber/np.maximum(1.e-10, abs(y-design@coeff)))
    return coeff[4:].reshape(2, 2)


def at_gauge(modes, length=L, location=.2343):
    curvature = shapes(np.array([location]), curvature=True, length=length)
    return modes*curvature*(.0005*1e6)


def feature(coef):
    A, B = coef[:, 0] - 1j*coef[:, 1]
    t0 = (-np.angle(A)) % (2*np.pi) / (2*np.pi*F[0])
    B *= np.exp(2j*np.pi*F[1]*t0)
    return np.array([abs(A), B.real, B.imag])


def solve(root):
    # Rising events trace the leading edge of the bright strip.
    modes = estimate(points(read(root)))
    return {'strain': feature(at_gauge(modes)).tolist()}


if __name__ == '__main__':
    path = Path(os.environ.get('VLE_WORKSPACE_DIR', '/workspace'))
    (path/'answer.json').write_text(json.dumps(solve(path))+'\n', encoding='utf-8')
