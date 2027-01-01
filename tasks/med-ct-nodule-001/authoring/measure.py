"""Recompute selected 3-D candidates and a conservative count of vessel-like profiles."""
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.spatial.distance import pdist

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "solution"))
from solve import candidates, lung_mask

a = np.stack([np.asarray(Image.open(p), dtype=np.float32) - 32768
              for p in sorted((ROOT / "environment/assets").glob("z_*.png"))])
s = ndi.gaussian_filter(a, (0, 1.35, .75))
dense = (s > -200) & lung_mask(a)
profiles = []
for k in range(1, len(a) - 1):
    labels, _ = ndi.label(dense[k])
    # Demand at least one nearby continuation on BOTH adjacent sections.
    overlap = ndi.maximum_filter(dense[k-1], 7) & ndi.maximum_filter(dense[k+1], 7)
    count = 0
    for i, box in enumerate(ndi.find_objects(labels), 1):
        shape = [b.stop - b.start for b in box]
        if 2 <= min(shape) and max(shape) < 18 and np.any(overlap[box] & (labels[box] == i)):
            count += 1
    profiles.append(count)

# Sensitivity of the small unmarked Hessian distractor to the display cutoff.
spans = {}
for hu in (-350, -400, -450):
    labels, _ = ndi.label(s[17] > hu)
    idx = labels[223, 275]
    assert idx != 0
    spans[hu] = float(pdist(np.argwhere(labels == idx)).max() * .626953)

ranked = sorted(candidates(a), key=lambda item: item[0], reverse=True)
print(json.dumps(dict(
    section_profile_counts_z01_to_z30=profiles,
    total_profiles=sum(profiles),
    distractor_275_223_17_span_mm_by_HU=spans,
    candidates=[dict(xyz=point[::-1].round(3).tolist(), score=float(score),
                     core_HU=core, continuation_HU=through)
                for score, point, core, through in ranked]), indent=2))
