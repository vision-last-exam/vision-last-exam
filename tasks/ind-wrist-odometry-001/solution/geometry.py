"""Project twelve virtual points on one arm and fit three angles per frame."""

import cv2 as cv
import numpy as np


def pose(ang, side, p):
    # World units are millimeters. The elbow and wrist follow the common
    # pitch plane rotated about the vertical axis of the arm base.
    a, b, c = ang.T
    s = 1 if side == 0 else -1
    h = a + p[9 + side]
    dh = np.array([-np.sin(h), np.cos(h), np.zeros_like(h)]).T
    z = np.array([0.0, 0.0, 1.0])
    O = np.array([-s * p[8] / 2.0, 0, 0])
    S = O + 20 * dh + 113.5 * z
    E = S - 264 * np.cos(b[:, None]) * dh + 264 * np.sin(b[:, None]) * z
    d = b - c
    v = dh * np.cos(d[:, None]) - z * np.sin(d[:, None])
    w = dh * np.sin(d[:, None]) + z * np.cos(d[:, None])
    W = E + 245 * v + 60 * w
    normal = np.stack([np.cos(h), np.sin(h), np.zeros_like(h)], -1)
    return S, E, W, normal, v, w


def project(pts, p):
    # p focal, tilt,roll,twist, x,y,z, k, span, t1,t2, k2
    mat = cv.Rodrigues(p[1:4])[0]
    cam = ((pts - p[4:7]) @ mat.T) * np.array([1.0, -1.0, -1.0])
    n = cam[..., :2] / cam[..., 2:]
    # The radial polynomial was fitted within the observed field.
    # Hold the scale fixed past r = 0.8. This empirical feature map
    # is used only in the forward direction, never as an inverse lens model.
    r2 = np.minimum(0.8**2, np.sum(n**2, -1, keepdims=True))
    return np.array([160, 90]) + p[0] * n * (1 + r2 * p[7] + r2 * r2 * p[11])


def marks(q, s, p):
    S, E, W, N, v, w = pose(q, s, p)
    return project(
        np.stack(
            (
                E,
                W,
                S + 0.63 * (E - S),
                E + 125 * v + 40 * w,
                E + 212 * v + 56 * w,
                E + 45 * N,
                E - 45 * N,
                E + 89 * v + 62 * w,
                W + 40 * N,
                W - 40 * N,
                S + 0.35 * (E - S),
                E + 55 * v + 28 * w,
            ),
            1,
        ),
        p,
    )


def triplet(q, s, p):
    xy = marks(q, s, p)
    xy = (xy + 0.5) * [170.0 / 320.0, 96.0 / 180.0]
    if s:
        xy[..., 0] = 170.0 - xy[..., 0]
    return xy / 4.0


def pointmap(z):
    # Positive peak and subpixel shift from the surrounding heatmap
    a = z.reshape(-1, 12, 576)
    idx = a.argmax(-1)
    val = a.max(-1)

    def sample(dx, dy):
        x = idx % 24 + dx
        y = idx // 24 + dy
        return np.take_along_axis(a, ((y % 24) * 24 + x % 24)[:, :, None], axis=-1)[
            :, :, 0
        ].clip(0.02)

    def diff(dx, dy):
        k = np.log(sample(dx, dy))
        m = np.log(sample(-dx, -dy))
        t = 0.5 * (k - m) / (2 * np.log(val.clip(0.02)) - k - m).clip(0.15)
        return t.clip(-0.5, 0.5)

    ix = idx % 24
    iy = idx // 24
    xy = np.stack((ix + 0.5 + diff(1, 0), iy + 0.5 + diff(0, 1)), 2)
    v = val.clip(0, 1) ** 2
    v *= (ix > 0) & (ix < 23) & (iy > 0) & (iy < 23)
    return np.dstack((xy, v))


def refine(a, k, s, p, reg=0.08, it=8):
    # Gauss-Newton with robust landmark weights, damped by the angle prior.
    # Each step approximates the Jacobian of that same projected mechanism.
    q = a.copy()
    for i in range(it):
        pred = triplet(q, s, p)
        residual = k[:, :, :2] - pred
        norm = np.sum(residual**2, axis=2)
        wk = k[:, :, 2] / (1 + norm / (0.9 + max(0, 3 - i)) ** 2)
        grad = np.stack(
            [(triplet(q + j, s, p) - pred) * 1000 for j in np.eye(3) * 0.001], axis=-1
        )
        j = grad.reshape(len(q), -1, 3)
        jt = (grad * wk[:, :, None, None]).reshape(len(q), -1, 3).transpose(0, 2, 1)
        H = jt @ j
        prior = reg * np.diag([240.0, 230.0, 110.0])
        err = (jt @ residual.reshape(len(q), -1, 1))[:, :, 0] + (a - q) @ prior
        step = np.linalg.solve(H + prior + np.eye(3) * 0.7, err[:, :, None])[:, :, 0]
        q += np.clip(step, -0.20, 0.20)
    return q
