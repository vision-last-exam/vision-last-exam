"""Focus the changed return field using the pulse that crossed the window first."""
from pathlib import Path
import os
import json

import cv2 as cv
import numpy as np
from scipy import ndimage as ndi
from scipy import fft, signal

NFFT = 512
STEP = 1280000 / NFFT
BURST = 5 * 1280000 / 100000


def read_window(folder, prefix):
    tiles = []
    for i in range(14):
        a = cv.imread(str(folder / f"{prefix}{i:02d}.png"), cv.IMREAD_UNCHANGED)
        tiles.append(a.reshape(4, 125, 8, 125).transpose(0, 2, 1, 3).reshape(32, 125, 125))
    return (np.vstack(tiles).astype(np.float32)-32768) / 256000


def offset(a, b):
    k = 96
    score = sum(cv.matchTemplate(x, y[8:-8, 8:-8], cv.TM_CCORR)
                for x, y in zip(a[:k], b[:k]))
    return tuple(8-int(x) for x in np.unravel_index(score.argmax(), score.shape))


def residual(a, b, width=36):
    """Remove the repeated pulse, allowing for changes in position, phase and gain."""
    u = np.roll(a, offset(a, b), axis=(1, 2))
    z = np.zeros_like(u)
    for lo in range(0, len(a), width):
        block = slice(lo, lo+width)
        it = u[block]
        if len(it) < 2:
            continue
        terms = np.stack([it, *np.gradient(it)], axis=-1)
        x = terms[:, 7:-7, 7:-7].reshape(-1, 4).astype(float)
        y = b[block, 7:-7, 7:-7].reshape(-1).astype(float)
        w = np.linalg.lstsq(x, y, rcond=None)[0].astype(np.float32)
        z[block] = b[block]-np.einsum("ijkl,l->ijk", terms, w)
    return z


def dispersion(a):
    """Estimate directional phase slopes from the direct wave, in radians per mm."""
    angle = np.deg2rad(np.arange(360))[:, None]
    radius = np.arange(24, 58)
    col = np.float32(62+np.cos(angle)*radius)
    row = np.float32(62+np.sin(angle)*radius)
    direct = np.stack([cv.remap(frame, col, row, cv.INTER_LINEAR) for frame in a[:114]])
    direct *= signal.windows.tukey(len(direct), alpha=.25).astype("f")[:, None, None]
    f = fft.rfft(direct, NFFT, axis=0)

    def increment(dx):
        z = np.sum(f[:, :, :-dx]*f[:, :, dx:].conj(), axis=2)
        return ndi.gaussian_filter1d(z, 6, axis=1, mode="wrap")

    # A short baseline selects the branch of the more precise long baseline.
    k = np.angle(increment(2))/2
    k += np.angle(increment(5)*np.exp(-5j*k))/5
    return .5*(k+np.roll(k, 180, axis=1))


def focus(a, change, first=192, isotropic=False):
    """Coherently sum propagation from the transmitter to a scatterer and back."""
    y, x = np.mgrid[-62:63, -62:63].astype(np.float32)
    t = np.arange(len(change))
    gate = np.sin(.5*np.pi*np.clip((t-first)/26, 0, 1))**2
    gate *= np.sin(.5*np.pi*np.clip((len(change)-t)/24, 0, 1))**2
    taper = np.clip((64-np.hypot(x, y))/16, 0, 1)
    w = fft.rfft(change*gate.astype("f")[:, None, None]*taper, NFFT, axis=0)
    slopes = dispersion(a)

    # 640 > 2*(241+62), so the search window has no circular aliasing.
    grid = np.fft.fftfreq(640).astype("f")*640
    col, row = np.meshgrid(grid, grid)
    r = np.hypot(row, col)
    direction = np.rad2deg(np.arctan2(row, col)) % 360
    estimate = np.zeros_like(r, dtype="complex64")
    for i in range(30, 52):
        scale = slopes[i]
        if isotropic:
            k = np.median(scale)
        else:
            k = np.interp(direction, np.arange(360), scale, period=360).astype("f")
        phase = k*r
        tile = np.zeros_like(estimate)
        tile[:125, :125] = w[i]
        tile = np.roll(tile, (-62, -62), axis=(0, 1))
        back = fft.ifft2(fft.fft2(tile)*fft.fft2(np.exp(1j*phase)))
        estimate += back*np.exp(1j*(phase+2*np.pi*i*(BURST/2)/NFFT))
    index = np.arange(-241, 242) % 640
    return np.abs(estimate[np.ix_(index, index)])


def locate(image):
    # Smooth over one carrier wavelength. Use the connected half-height
    # region so that one bright edge does not set the inspection centre.
    y, x = np.mgrid[-241:242, -241:242]
    energy = ndi.gaussian_filter(image, 2*np.pi/.575)
    energy[(abs(x) <= 62) & (abs(y) <= 62)] = 0
    components, _ = ndi.label(energy >= energy.max()/2)
    best = np.unravel_index(energy.argmax(), energy.shape)
    use = components == components[best]
    return [float(250+x[use].mean()), float(250+y[use].mean())]


def solve(folder):
    a, b = (read_window(folder, name) for name in "AB")
    return {"centre_mm": locate(focus(a, residual(a, b)))}


if __name__ == "__main__":
    root = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (root / "answer.json").write_text(json.dumps(solve(root)) + "\n", encoding="utf-8")
