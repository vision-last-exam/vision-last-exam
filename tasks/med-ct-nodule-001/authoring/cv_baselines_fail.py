"""Three independent top-1 predictions. Evaluate only after all choices have been frozen."""
import json
from pathlib import Path
import sys
import tempfile

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parents[1]
PITCH = np.array([1.25, 0.626953, 0.626953])


def lungs(a):
    out = np.zeros_like(a, bool)
    for i, sl in enumerate(a):
        ids, n = ndi.label(sl < -400)
        counts = np.bincount(ids.ravel())
        counts[np.unique(np.r_[ids[0], ids[-1], 0])] = 0
        air = np.isin(ids, np.flatnonzero(counts > 5000))
        # Closing recovers solid structures in and near the aerated lung.
        fat = ndi.distance_transform_edt(~air) <= 10
        out[i] = ndi.binary_fill_holes(ndi.distance_transform_edt(fat) > 10)
    return out


def components(a, lung):
    best = (-1, None)
    for threshold in (-300, -100, 0):
        labels, _ = ndi.label(lung & (a >= threshold), ndi.generate_binary_structure(3, 1))
        for i, box in enumerate(ndi.find_objects(labels), 1):
            size = np.array([s.stop - s.start for s in box]) * PITCH
            if max(size) > 15 or min(size) < 2:
                continue
            pts = np.argwhere(labels[box] == i) + [s.start for s in box]
            diameter = (6 * len(pts) * PITCH.prod() / np.pi)**(1/3)
            if not 3 <= diameter <= 10:
                continue
            eig = np.linalg.eigvalsh(np.cov((pts * PITCH).T))
            score = np.sqrt(eig[0]/eig[-1]) * np.exp(-.5*((diameter-7)/2)**2)
            if score > best[0]:
                best = score, pts.mean(0)
    return best[1]


def scale_space(a, lung):
    inside = lung & (a > -300)
    inside[:2] = inside[-2:] = False
    inside[:, :8] = inside[:, -8:] = False
    inside[:, :, :8] = inside[:, :, -8:] = False
    dog, hessian = (-np.inf, None), (-np.inf, None)
    for mm in (1.4, 1.9, 2.4):
        sigma = mm / PITCH
        g = ndi.gaussian_filter(a, sigma)
        diff = g - ndi.gaussian_filter(a, 1.6*sigma)
        diff[~inside] = -np.inf
        if diff.max() > dog[0]:
            dog = diff.max(), np.unravel_index(diff.argmax(), a.shape)
        # Scale-normalized 3-D Hessian. Favor bright blobs over ridges or sheets.
        where = np.where(inside)
        H = np.empty((len(where[0]), 3, 3))
        for i in range(3):
            grad = np.gradient(g, axis=i) * sigma[i]
            for j in range(i, 3):
                H[:, i, j] = H[:, j, i] = np.gradient(grad, axis=j)[where] * sigma[j]
        eig = np.linalg.eigvalsh(-H)
        score = np.maximum(eig[:, 0], 0)**2 / np.maximum(eig[:, 2], 1e-5)
        if score.max() > hessian[0]:
            hessian = score.max(), [axis[score.argmax()] for axis in where]
    return dog[1], hessian[1]


def main():
    a = np.stack([np.asarray(Image.open(p), dtype=np.float32) - 32768
                  for p in sorted((ROOT / "environment/assets").glob("z_*.png"))])
    mask = lungs(a)
    dog, hessian = scale_space(a, mask)
    picks = {"threshold_cc": components(a, mask), "DoG": dog, "Hessian": hessian,
             "text_center": (16, 192, 192), "metadata_center": np.array(a.shape)//2}
    sys.path.insert(0, str(ROOT / "tests"))
    from evaluate import grade
    result = {}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "answer.json"
        for name, zyx in picks.items():
            point = np.rint(zyx).astype(int)[::-1].tolist()
            path.write_text(json.dumps({"nodule_xyz": point}), encoding="utf-8")
            result[name] = dict(nodule_xyz=point, reward=grade(path))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
