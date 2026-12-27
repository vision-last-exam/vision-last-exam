#!/usr/bin/env python3
"""Generate the six white-light thin-film reflection images for phys-thinfilm-code-001.

Model: single-layer SiO2 film on a semi-infinite Si substrate, collimated white light.
Camera RGB response: Gaussian sensitivities R(610 nm, sigma 38 nm), G(545, 42), B(465, 35).
Images are 8-bit sRGB-encoded with a fixed exposure; a 16-pixel bare-silicon border
(thickness 0 nm) provides the exposure reference. Six circular pads (radius 48 px)
have thicknesses 100 nm + 8 nm * digit for digits 4,1,7,3,0,5 (GT code 417305).
"""
import numpy as np
import cv2
from PIL import Image
from pathlib import Path

TASK = Path(__file__).resolve().parent.parent
ASSETS = TASK / "environment" / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

W, H = 1024, 768
CODE = "417305"
ANGLES_DEG = [0, 10, 20, 30, 40, 50]
CENTERS = [(160 + i * 140, 384) for i in range(6)]
PAD_RADIUS = 48
BORDER = 16

LAM = np.linspace(400.0, 700.0, 61)
N_FILM = 1.46
N_SUB = 3.9


def gauss(center, width):
    return np.exp(-0.5 * ((LAM - center) / width) ** 2)


SENS = np.stack([gauss(610, 38), gauss(545, 42), gauss(465, 35)], axis=1)
WSUM = SENS.sum(axis=0)


def reflectance_rgb(hmap, theta):
    h_flat = np.asarray(hmap, dtype=np.float64).reshape(-1)
    sin_t = np.sin(theta) / N_FILM
    cos_t = np.sqrt(1.0 - sin_t * sin_t)
    r01 = (1.0 - N_FILM) / (1.0 + N_FILM)
    r12 = (N_FILM - N_SUB) / (N_FILM + N_SUB)
    out = np.empty((h_flat.size, 3), dtype=np.float64)
    bs = 20000
    for i in range(0, h_flat.size, bs):
        hh = h_flat[i:i + bs, None]
        beta = 2.0 * np.pi * N_FILM * hh * cos_t / LAM[None, :]
        e = np.exp(2j * beta)
        r = (r01 + r12 * e) / (1.0 + r01 * r12 * e)
        R = (np.abs(r) ** 2).astype(np.float64)
        out[i:i + bs] = (R @ SENS) / WSUM
    return out.reshape(tuple(np.shape(hmap)) + (3,))


def make_hmap():
    hmap = np.full((H, W), 20.0, dtype=np.float64)  # native oxide field
    yy, xx = np.mgrid[0:H, 0:W]
    for i, ch in enumerate(CODE):
        cx, cy = CENTERS[i]
        h_pad = 100.0 + 8.0 * int(ch)
        mask = (xx - cx) ** 2 + (yy - cy) ** 2 <= PAD_RADIUS ** 2
        hmap[mask] = h_pad
    rng = np.random.default_rng(7)
    noise = cv2.GaussianBlur(rng.normal(0, 0.5, (H, W)).astype(np.float32), (0, 0), 3) * 1.2
    hmap = hmap + noise
    hmap[:BORDER, :] = 0.0
    hmap[-BORDER:, :] = 0.0
    hmap[:, :BORDER] = 0.0
    hmap[:, -BORDER:] = 0.0
    return hmap


def main():
    hmap = make_hmap()
    ref = reflectance_rgb(np.zeros((1, 1)), 0.0)[0, 0]
    gain = (215.0 / 255.0) / ref.mean()
    rng = np.random.default_rng(12345)
    for ang in ANGLES_DEG:
        theta = np.deg2rad(ang)
        rgb = np.clip(reflectance_rgb(hmap, theta) * gain, 0.0, 1.0)
        srgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * np.power(rgb, 1.0 / 2.4) - 0.055)
        srgb = np.clip(srgb + rng.normal(0, 0.0028, srgb.shape), 0.0, 1.0)
        img = (srgb * 255.0 + 0.5).astype(np.uint8)
        Image.fromarray(img).save(ASSETS / f"film_{ang:02d}deg.png")
    print("generated 6 images in", ASSETS)


if __name__ == "__main__":
    main()