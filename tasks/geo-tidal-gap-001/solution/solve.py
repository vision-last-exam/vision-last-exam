from pathlib import Path
import numpy as np
import cv2 as cv
import json, sys, itertools
from scipy.optimize import differential_evolution
import scipy.fft as ft
from scipy.fft import fftn
from scipy.ndimage import gaussian_filter, map_coordinates


def movie(folder):
    cap = cv.VideoCapture(str(folder / "channel.mp4"))
    return (
        np.array([cap.read()[1][:, :, 1] for _ in range(960)])
        .reshape(960, 224, 2, 224)
        .transpose(0, 2, 1, 3)
    )


def spectrum(v, w=96, t=150):
    N = len(v[0])
    F = len(v)
    filt = (
        np.hanning(w)[None, :, None]
        * np.hanning(w)[None, None, :]
        * np.hanning(t)[:, None, None]
    )
    filt = filt.astype("float32")
    s = 0
    for i, j, k in itertools.product(
        range(0, F - t + 1, t), range(0, N - w + 1, w), range(0, N - w + 1, w)
    ):
        q = v[i : i + t, j : j + w, k : k + w].astype("float32")
        q -= q.mean(0, keepdims=True)
        q /= np.maximum(1, q.std(0, keepdims=True))
        s += abs(fftn(q * filt)) ** 2
    return s


def values(P, limits=(0.03, 0.25)):
    t, w, _ = P.shape
    gy, gx = np.meshgrid(np.fft.fftfreq(w), np.fft.fftfreq(w), indexing="ij")
    r = np.hypot(gy, gx)
    ix = (r > limits[0]) & (r <= limits[1]) & (gx > 0)
    return gx[ix], gy[ix], r[ix], P[:, ix]


def twospec(v, w=112, t=240):
    return np.stack([spectrum(x, w, t) for x in v.transpose(1, 0, 2, 3)])


def croppeak(P, bounds, width=1.5):
    x, y, r, s = values(P, bounds)
    n = len(s)
    q = gaussian_filter(s, (width, 0), mode="wrap")
    q /= q.max(0) + 1e-5

    def val(f):
        z = -f * (n / 30)
        h = np.floor(z).astype(int)
        a = np.arange(len(z))
        return q[h % n, a] * (1 - z + h) + q[(h + 1) % n, a] * (z - h)

    return x, y, r, val


def disperse(P, lo=0.02, hi=0.16, width=1, mcap=0.20):
    x, y, r, val = croppeak(P, (lo, hi), width)

    def loss(u):
        ux, uy, s = u
        k = 2 * np.pi * r / s
        shift = ux * x + uy * y
        a = np.sqrt((9.81 + 7.28e-5 * k * k) * k) / (2 * np.pi)
        return -np.maximum(val(shift + a), val(shift - a)).mean()

    sol = differential_evolution(
        loss, [(-40, 40), (-40, 40), (0.004, mcap)], seed=0, popsize=13, tol=0.00001
    )
    return sol.x, -sol.fun


def foamspeed(P, lo=0.04, hi=0.23, width=1):
    x, y, r, val = croppeak(P, (lo, hi), width)

    def loss(u):
        return -val(u[0] * x + u[1] * y).mean()

    sol = differential_evolution(
        loss, [(-35, 35), (-35, 35)], seed=5, popsize=10, tol=0.0001
    )
    return sol.x, -sol.fun


def fitpair(a, b, cut=0.04, high=0.23, width=1):
    allfits = [foamspeed(p, cut, high, width) for p in [a, b]]
    return max(allfits, key=lambda x: x[1])


def surface(v, gamma=0.5):
    n, w = v.shape[0], v.shape[2]
    z = v.astype(np.float32)
    z -= z.mean(axis=0, keepdims=True)
    return z


def lagmap(v, w=160, gamma=0.5):
    # slices x sample, FFT time, row
    n, h = v.shape[0], v.shape[2]
    z = surface(v)
    K = np.stack([z[:, 0, :, -w:][:, :, ::-1], z[:, 1, :, :w]], axis=0)

    def convert(x):
        return ft.rfft2(x.transpose(2, 0, 1).copy(), s=(2 * n, 2 * h), axes=(1, 2))

    a, b = map(convert, K)
    G = np.sqrt(np.mean(abs(a) ** 2, axis=0) * np.mean(abs(b) ** 2, axis=0))
    filt = (gaussian_filter(G, (4, 1)) + 0.02 * G.mean()) ** (-gamma)
    return a, b, filt


def maps(a, b, filt, n):
    # Covariance of complete opposing edges for total inward distance d
    for d in n:
        i = np.arange(max(0, d - len(a) + 1), min(d + 1, len(a)))
        m = (a[i].conj() * b[d - i]).mean(0)
        yield ft.fftshift(ft.irfft2(m * filt))


def tensor(x, w=40, gamma=1):
    # narrow opposing strips only
    a, b, f = lagmap(x, w, gamma)
    ds = np.arange(0, w, 2)
    v = np.stack([q[len(x) : len(x) + 650] for q in maps(a, b, f, ds)])
    return ds, v


def stats(ds, v, dx, dy=0, span=200, smooth=3):
    nx = v.shape[2] // 2
    total = []
    for d, q in zip(ds, v):
        t = np.arange(1, span + 1)[:, None] / dx + d / dx
        y = np.arange(-100, 101)[None, :] + dy * t
        u = map_coordinates(q, np.broadcast_arrays(t, y + nx), order=1)
        total.append(u / u.std())
    r = gaussian_filter(np.mean(total, axis=0), (smooth, 1))
    i, j = np.unravel_index(r.argmax(), r.shape)
    return i + 1, 100 - j, round(float(r[i, j] / r.std()), 2)


def recover(f, dr, s, n=40):
    dx, dy = dr / 30
    t = stats(*f, dx, dy)
    return (np.array([t[0] + 223, t[1]]) * s, t[2])


def estimate(x):
    # Waves are Doppler shifted. Their intrinsic curvature supplies a
    # length scale. Fit dispersion on the largest windows, where the
    # wavenumber is resolved best.
    P = twospec(x, 224, 240).mean(0)
    wave, _ = disperse(P, 0.015, 0.12)
    del P
    # A local high-intensity tail emphasizes drifting foam in the view
    # that contains it. Its speed differs from that of the bright crests.
    bright = np.maximum(x.astype("float32") - np.percentile(x, 98), 0)
    drift, _ = fitpair(*twospec(bright, 112, 240))
    del bright
    # Correlate opposing vertical strips as row-time images. Moving an
    # edge inward increases the travel time to the other strip. Align
    # the resulting correlation maps along that family of lags.
    f = tensor(x)
    result, _ = recover(f, drift, wave[2])
    return result


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    pos = estimate(movie(folder))
    (folder / "answer.json").write_text(json.dumps(dict(offset=pos.round(5).tolist())))
