"""Count resolved line segments as a clutter proxy. Requires scikit-image 0.26."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.morphology import skeletonize

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from solve import PITCH, lung_mask

a = np.stack([np.asarray(Image.open(p), dtype=np.float32) - 32768
              for p in sorted((ROOT / "environment/assets").glob("z_*.png"))])
m = lung_mask(a)
s = ndi.gaussian_filter(a, (0, 1.35, .75))
structure = np.ones((3,3,3), dtype=np.uint8)
for t in (-400, -350, -300):
    labels, _ = ndi.label((s > t) & m, structure)
    trees = np.bincount(labels.ravel()) >= 200
    trees[0] = False
    skeleton = skeletonize(trees[labels])
    degree = ndi.convolve(skeleton.astype(np.uint8), structure, mode="constant") - skeleton
    forks = skeleton & (degree >= 3)
    adjacent = ndi.binary_dilation(forks, structure)
    runs, _ = ndi.label(skeleton & ~forks, structure)
    spans = []
    for i, box in enumerate(ndi.find_objects(runs), 1):
        region = runs[box] == i
        if box[0].stop - box[0].start < 2 or not np.any(adjacent[box] & region):
            continue
        extent = np.ptp(np.argwhere(region), axis=0) * PITCH
        spans.append(np.linalg.norm(extent))
    print(t, "HU, segments touching forks with bounding diagonals >=3 mm",
          int((np.array(spans) >= 3).sum()))
