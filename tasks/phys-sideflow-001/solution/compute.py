"""Estimate volume rate from transverse flux. Read only the supplied PNGs."""
import json
import os
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi


def tiles(path):
    image = np.asarray(Image.open(path))
    return image.reshape(8, 42, 10, 64).transpose(0, 2, 1, 3).reshape(80, 42, 64)


def read(base):
    mag = tiles(base / "anatomy.png")
    side = np.stack([tiles(base / f"side{i:02}.png") for i in range(20)])
    return mag, side


def lumen(image, threshold):
    labels, _ = ndi.label(image >= threshold)
    counts = np.bincount(labels.ravel())
    edge = np.r_[labels[0], labels[-1], labels[:, 0], labels[:, -1]]
    counts[edge] = counts[0] = 0
    return labels == counts.argmax()


def fit(mag, raw, threshold=115, pad=2, venc=5, lift=True, sections=slice(None)):
    tubes = np.stack([lumen(im, threshold) for im in mag])
    region = np.stack([ndi.binary_dilation(m, iterations=pad) for m in tubes])
    u = (raw.astype(float) * (2 * venc / 4095)) - venc
    if lift:
        # The tube sweeps towards smaller x in the direction of flow.
        core = ndi.binary_erosion(tubes, structure=np.ones((1, 3, 3)))
        u -= 2 * venc * (core & (u > 0.30 * venc))

    # Integrate over z. The two in-plane pitches dx and dy are equal.
    transverse = -(u * region).sum(axis=2) * (0.34375 * 0.375 / 100)
    mean = transverse.mean(axis=0)
    w = mean.sum(axis=-1)
    moment = mean @ np.arange(mean.shape[1])
    # Trapezoidal integral of the lateral transport along the tube.
    mass = transverse.sum(axis=-1)
    integral = np.cumsum(mass, axis=1) - 0.5 * mass
    # Fit I(y) = Q * C(y) + b, with C = moment / w, weighted by w**2.
    # Multiply both sides by w to avoid dividing by a nearly zero resultant.
    design = np.column_stack([moment, w])[sections]
    rhs = integral[:, sections].T * w[sections, None]
    return np.linalg.lstsq(design, rhs, rcond=None)[0][0]


if __name__ == "__main__":
    root = Path(os.getenv("VLE_WORKSPACE_DIR", "/workspace"))
    rates = fit(*read(root))
    (root / "answer.json").write_text(json.dumps({"flow_ml_s": rates.tolist()}) + "\n",
                                      encoding="utf-8")
