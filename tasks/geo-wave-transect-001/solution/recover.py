import sys, json
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from PIL import Image


def feats(a):
    f = a.mean((1, 2))
    d = np.diff(a.astype(float), axis=0)
    m = abs(d).mean((1, 2))
    v = d.std((1, 2))
    st = a.std((1, 2))
    grad = abs(np.diff(a.astype(float), axis=2)).mean((1, 2))
    fd = abs(np.diff(a.astype(float), axis=1)).mean((1, 2))
    return np.array(
        [f[1:], np.diff(f), m, v, st[1:], grad[1:], fd[1:], m / (st[1:] + 0.1)]
    )


def graphs(q):
    out = []
    for i in range(q.shape[1]):
        for smooth in [0, 2, 8, 32]:
            x = q[:, i, :]
            if smooth:
                x = x - gaussian_filter1d(x, smooth, axis=1)
            s = np.corrcoef(x)
            out.append(s[:17, :17] + s[17:, 17:] - s[:17, 17:] - s[17:, :17])
    return np.stack(out)


def find(w):
    a = 1 - 2 * ((np.arange(65536)[:, None] >> np.arange(17)) % 2)
    v = ((a @ w) * a).sum(1)
    j = v.argmax()
    return a[j], np.round(v[j] - np.partition(v, -2)[-2], 3)


def spectra(a):
    # Orthorectified video in t,y,x order
    nt, ny, nx = a.shape
    a = a.astype(float) - a.mean(0)
    a -= a.mean((1, 2), keepdims=True)
    a /= np.maximum(a.std(0), 0.5)
    b = (
        a
        * np.hanning(nt)[:, None, None]
        * np.hanning(ny)[None, :, None]
        * np.hanning(nx)[None, None, :]
    )
    f = np.fft.fftn(b, axes=(0, 1, 2))
    return abs(f) ** 2


def scan(a, step=0.02):
    t, y, x = a.shape
    spec = np.mean([spectra(a[j : j + 144]) for j in range(0, t - 143, 72)], axis=0)
    n = len(spec)
    # Wave dispersion support across spatial frequencies
    u = np.arange(-1.5, 1.51, step)
    w = -np.fft.fftfreq(n, 1 / 30) * 2 * np.pi
    ky, kx = np.meshgrid(
        np.fft.fftfreq(y, 0.03) * 2 * np.pi,
        np.fft.fftfreq(x, 0.03) * 2 * np.pi,
        indexing="ij",
    )
    k = np.hypot(kx, ky)
    good = (k >= 8) & (k <= 68) & (kx > 6)
    k = k[good]
    kx = kx[good]
    ky = ky[good]
    a = spec[:, good]
    h = np.sqrt(9.81 * k)

    def interp(f):
        v = np.rint(-f * n / (30 * 2 * np.pi)).astype(int) % n
        return b[v, np.arange(len(k))]

    out = []
    for gamma in [0.5, 1.0]:
        b = gaussian_filter1d(a**gamma, 1.4, axis=0, mode="wrap")
        b /= np.maximum(b.sum(0), 1e-8)
        for shift in [0, 1]:
            S = interp(u[:, None] * kx - h * shift) + interp(
                u[:, None] * kx + h * shift
            )
            out.append(S.sum(1))
    return u, np.array(out)


def profile(pen, spectra, weight=1):
    # use relative spectral concentration per branch. combine the scores in a soft maximum
    q = spectra[:, :2].copy()
    v = (np.arange(q.shape[-1]) - 75) * 0.02
    q[:, 0] /= 2
    q /= np.median(q, axis=2)[:, :, None]
    # normalize peak scores from waves by the ratio of the two physical ridges
    a = q[:, 0] - 1
    b = (q[:, 1] - 1) * 2
    e = np.maximum(a, b * weight)
    u = np.where((v >= 0) & (v < 1.5))[0]
    v = v[u]
    e = e[:, u]
    e = e / np.maximum(e.max(1, keepdims=True), 0.1)
    diff = (v[None, :] - v[:, None]) ** 2
    back = []
    sc = e[0]
    for w in e[1:]:
        z = sc[None, :] - pen * diff
        back.append(z.argmax(1))
        sc = w + z.max(1)
    path = [sc.argmax()]
    for tr in back[::-1]:
        path.append(tr[path[-1]])
    return v[path[::-1]]


def load(ws):
    return np.stack(
        [
            np.asarray(Image.open(ws / f"s{i:02}{label}.png"))
            .reshape(16, 56, 18, 56)
            .transpose(0, 2, 1, 3)
            .reshape(288, 56, 56)
            for label in ("a", "b")
            for i in range(1, 18)
        ]
    )


def solve(ws):
    x = load(ws)
    w = graphs(np.stack([feats(a) for a in x]))
    i = np.arange(17)
    z, gap = find(
        w.reshape(8, 4, 17, 17)[:, 1:].mean((0, 1)) * np.exp(-abs(i[:, None] - i) / 4)
    )
    print("Coherence objective lead", gap)
    a = np.where(z > 0, 0, 1)
    scores = np.array([scan(v)[1] for v in x])
    u, v = [profile(20, scores[i + 17 * (a ^ k)]) for k in (0, 1)]
    if np.mean(u) < np.mean(v):
        u, v = v, u
        a = 1 - a
    return dict(fast_files=["ab"[q] for q in a], fast=u.tolist(), slow=v.tolist())


if __name__ == "__main__":
    ws = Path(sys.argv[1])
    (ws / "answer.json").write_text(json.dumps(solve(ws)) + "\n")
