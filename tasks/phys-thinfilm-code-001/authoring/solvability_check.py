#!/usr/bin/env python3
"""Independent recovery check for phys-thinfilm-code-001.

Reads the six public images, calibrates exposure from the bare-silicon border,
fits each pad's SiO2 thickness with the thin-film reflectance model, and prints
the decoded 6-digit code. Confirms the task is solvable from the supplied media.
"""
import numpy as np
from PIL import Image
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
ASSETS = TASK / "environment" / "assets"
ANGLES_DEG = [0, 10, 20, 30, 40, 50]
CENTERS = [(160 + i * 140, 384) for i in range(6)]
LAM = np.linspace(400.0, 700.0, 61)
N_FILM, N_SUB = 1.46, 3.9


def gauss(c, w):
    return np.exp(-0.5 * ((LAM - c) / w) ** 2)


SENS = np.stack([gauss(610, 38), gauss(545, 42), gauss(465, 35)], axis=1)
WSUM = SENS.sum(axis=0)


def refl(h, theta):
    h = np.asarray(h, dtype=float)
    sin_t = np.sin(theta) / N_FILM
    cos_t = np.sqrt(1.0 - sin_t ** 2)
    r01 = (1.0 - N_FILM) / (1.0 + N_FILM)
    r12 = (N_FILM - N_SUB) / (N_FILM + N_SUB)
    beta = 2.0 * np.pi * N_FILM * h[..., None] * cos_t / LAM
    e = np.exp(2j * beta)
    r = (r01 + r12 * e) / (1.0 + r01 * r12 * e)
    return ((np.abs(r) ** 2) @ SENS) / WSUM


def srgb_decode(x):
    x = np.asarray(x, dtype=float)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def main():
    imgs = [np.asarray(Image.open(ASSETS / f"film_{a:02d}deg.png")).astype(np.float64) / 255.0 for a in ANGLES_DEG]
    border = imgs[0][2:14, 50:970].reshape(-1, 3)
    lin = srgb_decode(border).mean(0)
    r0 = refl(np.array(0.0), np.deg2rad(0))
    gain = float((lin / r0).mean())

    hs = np.arange(60.0, 240.0, 0.1)
    pred = np.array([refl(hs, np.deg2rad(a)) for a in ANGLES_DEG])  # 6,N,3
    pred = (pred * gain).transpose(1, 0, 2)

    digits = []
    for i, (cx, cy) in enumerate(CENTERS):
        obs = []
        for k, a in enumerate(ANGLES_DEG):
            patch = imgs[k][cy - 18:cy + 18, cx - 18:cx + 18].reshape(-1, 3).mean(0)
            obs.append(srgb_decode(patch))
        obs = np.array(obs)
        err = ((pred - obs[None, :, :]) ** 2).sum(axis=(1, 2))
        h_best = float(hs[int(err.argmin())])
        digit = int(round((h_best - 100.0) / 8.0))
        print(f"pad {i+1}: thickness={h_best:.1f} nm -> digit {digit}")
        digits.append(digit)
    print("decoded code:", "".join(map(str, digits)))


if __name__ == "__main__":
    main()