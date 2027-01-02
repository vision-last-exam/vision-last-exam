"""Run with the unpacked DentVoxel v5 directory as the only argument."""
import hashlib
import json
from pathlib import Path
import random
import sys

import nibabel as nib
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path(sys.argv[1])
hashes = {}


def load(path):
    hashes[path.name] = hashlib.sha256(path.read_bytes()).hexdigest()
    image = nib.load(path)
    assert image.shape == (440, 440, 344)
    assert np.allclose(image.affine[:3, :3], np.diag([-0.3, -0.3, 0.3]))
    return image


def surface(mask):
    return np.argwhere(mask & ~binary_erosion(mask))


def proximity(tooth, canal):
    a, b = surface(tooth), surface(canal)
    d, near = cKDTree(b).query(a)
    rev = cKDTree(a).query(b)[0]
    i = int(d.argmin())
    s = int(np.sum((a[i] - b[near[i]]) ** 2))
    # Keep both sets of candidates. The judge also checks their joint distance.
    return dict(d2=s, t=a[d <= d[i] + 2 + 1e-9].tolist(),
                c=b[rev <= d[i] + 2 + 1e-9].tolist()), [a[i].tolist(), b[near[i]].tolist()]


def build():
    gt, oracle = {}, {}
    order = [1, 2, 3]
    random.Random(13).shuffle(order)
    for key, n in zip("ABC", order):
        raw = load(SOURCE / "image" / f"img{n:04}.nii.gz")
        labels = load(SOURCE / "label" / f"label{n:04}.nii.gz")
        assert np.allclose(raw.affine, labels.affine)
        img = np.asarray(raw.dataobj, dtype=np.float32)
        mask = np.asarray(labels.dataobj, dtype=np.uint8)
        for side, x0, canal, start, fdi in [('R', 56, 35, 32, 46), ('L', 256, 36, 24, 36)]:
            name = key + side
            crop = np.s_[x0:x0+128, 84:276, 40:200]
            local = mask[crop]
            assert (local == canal).sum() == (mask == canal).sum()
            gt[name], oracle[name] = {}, {}
            for offset in range(3):
                tid = start + offset
                assert (local == tid).sum() == (mask == tid).sum()
                if not (local == tid).any():
                    continue
                k = str(fdi + offset)
                gt[name][k], oracle[name][k] = proximity(local == tid, local == canal)
            # Serialize the native grid with one scanner-value window throughout.
            stack = np.rint(np.clip((img[crop] + 500) * (255 / 3500), 0, 255)).astype('uint8')
            for j, block in enumerate(stack.T.reshape(10, 4, 4, 192, 128)):
                pixels = block.transpose(0, 2, 1, 3).reshape(768, 512)
                Image.fromarray(pixels).save(ROOT / f'environment/assets/{name}_{j:02}.png')
    (ROOT / 'tests/gt.json').write_text(json.dumps(gt, separators=(',', ':')) + '\n')
    (ROOT / 'solution/reference.json').write_text(json.dumps(oracle, indent=2) + '\n')
    (ROOT / 'authoring/source.sha256').write_text(''.join(
        f'{hashes[k]}  {"image" if k.startswith("img") else "label"}/{k}\n' for k in sorted(hashes)))
    print(order)


if __name__ == '__main__':
    build()
