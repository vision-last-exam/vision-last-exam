"""Recover the spatially varying component of the winding stress."""

import cv2
import numpy as np


def reading(data, model, change, identities, support=35, band=5, weight=None):
    valid = (identities > 0) & (abs(model) > support)
    valid[:81] = False
    valid[-81:] = False
    if band:
        window = np.ones((band, band), np.uint8)
        id32 = identities.astype(np.float32)
        valid &= cv2.dilate(id32, window) == cv2.erode(
            np.where(id32, id32, 1000), window
        )
    assign = identities[valid] - 1
    ref = model[valid].astype(complex)
    tangent = change[valid].astype(complex) * np.deg2rad(0.16)
    obs = data[valid]
    scale = np.minimum(1, 12 / (abs(obs - ref) + 1.0e-6)) if weight else 1.0

    def collect(x):
        return np.bincount(assign, x * scale, minlength=512)

    # Fit one coefficient per tow and course, accounting for a local
    # constant shift of the optical axis.
    j = 1j * ref
    c = collect((j.conj() * tangent).real) / np.maximum(collect(abs(j) ** 2), 1)
    part = tangent - c[assign] * j
    G = collect((part.conj() * tangent).real)
    b = collect((part.conj() * (obs - ref)).real)
    return np.stack((G, b)).reshape(2, 16, 32)
