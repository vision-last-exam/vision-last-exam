"""Self-calibrate the single-shell diffusion response, then fix its frame."""

import json
import sys
from itertools import product
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates


def unit(rows):
    return rows / np.linalg.norm(rows, axis=1, keepdims=True)


CAL = unit(np.array([[78242, -30546, 42218], [-55824, 51060, 55796],
                     [78106, 44826, -26920]]))
QUERIES = [f"q{i:02d}" for i in range(1, 62)]


def load(root):
    volumes = []
    for name in ["c1", "c2", "c3", *QUERIES]:
        with Image.open(root / f"{name}.png") as image:
            rows = np.asarray(image, dtype=float).reshape(4, 64, 6, 48)
        tiles = rows.transpose(0, 2, 1, 3).reshape(24, 64, 48)
        volumes.append(tiles.transpose(2, 1, 0) / 64)
    return np.stack(volumes, axis=-1)


def register(data):
    """Groupwise affine alignment; linearize about the common target."""
    shape = data.shape[:3]
    xyz = np.indices(shape).reshape(3, -1)
    basis = np.column_stack([xyz.T / shape - .5, np.ones(xyz.shape[1])])
    inside = np.all(np.abs(basis[:, :3]) < .445, axis=1)
    transforms = np.zeros((data.shape[-1], 3, 4))

    def sample(images):
        return np.stack([
            map_coordinates(vol, xyz + t @ basis.T, order=1, mode="nearest")
            for vol, t in zip(np.moveaxis(images, -1, 0), transforms)
        ])

    for sigma, count in [(1.25, 4), (.7, 3)]:
        smooth = gaussian_filter(data, (sigma, sigma, sigma, 0))
        target = smooth.mean(-1)
        for _ in range(count):
            grad = np.array(np.gradient(target)).reshape(3, -1)
            jac = (grad.T[:, :, None] * basis[:, None, :]).reshape(-1, 12)
            # Include nuisance gain and offset when estimating displacements.
            ref = target.ravel()
            design = np.column_stack([jac, ref, np.ones(len(ref))])[inside]
            current = sample(smooth)
            delta = (ref - current)[:, inside] @ np.linalg.pinv(design).T
            transforms += delta[:, :12].reshape(-1, 3, 4)
            target = current.mean(0).reshape(shape)
    return sample(data).T.reshape(data.shape)


def contrasts(data):
    # Remove boundary interpolation and double-center log magnitudes.
    blur = gaussian_filter(data, (.65, .65, .65, 0))
    x = blur[3:-3, 3:-3, 2:-2].reshape(-1, data.shape[-1])
    x = np.log(x.clip(100))
    x -= x.mean(axis=0)
    return x - x.mean(axis=1, keepdims=True)


# Orthonormal basis for symmetric traceless matrices under Frobenius product.
BASIS = unit(np.array([
    [1, 0, 0, 0, -1, 0, 0, 0, 0],
    [1, 0, 0, 0, 1, 0, 0, 0, -2],
    [0, 1, 0, 1, 0, 0, 0, 0, 0],
    [0, 0, 1, 0, 0, 0, 1, 0, 0],
    [0, 0, 0, 0, 0, 1, 0, 1, 0],
]))


def lift(g):
    # Traceless coordinates of gg' - I/3; I/3 is orthogonal to BASIS.
    return (g[:, :, None] * g[:, None, :]).reshape(-1, 9) @ BASIS.T


def project(x):
    # Nearest unit rank-one projector uses the largest algebraic eigenvalue.
    return np.linalg.eigh((x @ BASIS).reshape(-1, 3, 3))[1][:, :, -1]


def orthogonal(m):
    left, _, right = np.linalg.svd(m)
    return left @ right


def unmix(x, starts=32):
    eig, vectors = np.linalg.eigh(x.T @ x)
    # Uniform spherical sampling gives E[q q'] = (2/15) I in this basis.
    u = vectors[:, -5:] * np.sqrt(len(vectors) * 2 / 15)
    rng = np.random.default_rng(392)
    candidates = []
    for _ in range(starts):
        rotation = orthogonal(rng.normal(size=(5, 5)))
        for _ in range(50):
            g = project(u @ rotation)
            rotation = orthogonal(u.T @ lift(g))
        candidates.append((np.linalg.norm(lift(g) - u @ rotation), g))
    candidates.sort(key=lambda pair: pair[0])
    g = candidates[0][1]
    # Relax isotropic whitening for finite sampling and imperfect tissue fits.
    for _ in range(4):
        g = project(u @ np.linalg.lstsq(u, lift(g), rcond=None)[0])
    return g, eig, np.array([score for score, _ in candidates])


def orient(g, calibration=CAL):
    # Overall sign is free, leaving four independent sign hypotheses.
    fits = []
    for s, t in product([1, -1], repeat=2):
        a = calibration * np.array([1, s, t])[:, None]
        aligned = g @ orthogonal(g[:3].T @ a)
        fits.append((np.linalg.norm(aligned[:3] - a), aligned))
    return sorted(fits, key=lambda pair: pair[0])


def encode(rows):
    return dict(zip(QUERIES, np.rint(rows * 100000).astype(int).tolist(), strict=True))


if __name__ == "__main__":
    root = Path(sys.argv[1])
    directions, _, _ = unmix(contrasts(register(load(root))))
    calibrated = orient(directions)[0][1]
    (root / "answer.json").write_text(json.dumps(encode(calibrated[3:])) + "\n")
