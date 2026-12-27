#!/usr/bin/env python3
"""Independent recovery check for art-mirrorball-code-001.

Uses only the two public photos plus the camera/sphere parameters stated in
instruction.md (f = 1800 px, principal point at image centre, camera aimed at
sphere centre, camera distance 0.300 m, sphere radius 0.080 m). It inverts the
specular reflection on the chrome sphere, samples the environment into an
equirectangular map (in camera coordinates), and saves the unrolled panorama
showing the readable 6-character code K7M4Q9.
"""
import math
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

TASK = Path(__file__).resolve().parent.parent
ASSETS = TASK / "environment" / "assets"
OUT = TASK / "authoring"

W, H = 1600, 1200
CX, CY = 800.0, 600.0
F_PX = 1800.0
R = 0.08
D = 0.30


def unwrap(path, outpath):
    img = np.asarray(Image.open(path))
    r_px = F_PX * R / math.sqrt(D * D - R * R)
    EW, EH = 1440, 720
    phi = np.linspace(-math.pi, math.pi, EW, endpoint=False)
    theta = np.linspace(math.pi / 2, -math.pi / 2, EH)
    PH, TH = np.meshgrid(phi, theta)
    ex = np.sin(PH) * np.cos(TH)
    ey = -np.sin(TH)
    ez = -np.cos(PH) * np.cos(TH)
    Px = np.zeros_like(PH)
    Py = np.zeros_like(PH)
    Pz = np.full_like(PH, D - R)
    for _ in range(25):
        nrm = np.sqrt(Px * Px + Py * Py + Pz * Pz)
        dx, dy, dz = Px / nrm, Py / nrm, Pz / nrm
        nx, ny, nz = ex - dx, ey - dy, ez - dz
        nn = np.sqrt(nx * nx + ny * ny + nz * nz) + 1e-12
        nx, ny, nz = nx / nn, ny / nn, nz / nn
        Px, Py, Pz = R * nx, R * ny, D + R * nz
    dpx = Px / Pz * F_PX + CX
    dpy = Py / Pz * F_PX + CY
    sample = cv2.remap(img, dpx.astype(np.float32), dpy.astype(np.float32), cv2.INTER_LINEAR, borderValue=(0, 0, 0))
    dist = np.sqrt((dpx - CX) ** 2 + (dpy - CY) ** 2)
    sample[dist > r_px * 0.999] = 0
    Image.fromarray(sample).save(outpath)
    return sample


def main():
    for k in (1, 2):
        unwrap(ASSETS / f"mirror_{k}.png", OUT / f"unwrap_check_{k}.png")
        print(f"wrote {OUT / f'unwrap_check_{k}.png'}")


if __name__ == "__main__":
    main()