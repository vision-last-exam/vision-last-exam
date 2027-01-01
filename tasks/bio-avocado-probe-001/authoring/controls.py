"""Original two-step controls with the revised verifier. Compare fitting an ellipse to actually traversing the air region."""
import json
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path[:0] = [str(ROOT / "solution"), str(ROOT / "tests")]
import coarse as s
from evaluate import measure


def major_axis(field):
    lab, _ = ndi.label(field >= 1 / s.PITCH, np.ones((3, 3, 3)))
    sizes = np.bincount(lab.ravel())
    points = np.argwhere(lab == sizes[1:].argmax()+1)
    _, vec = np.linalg.eigh(np.cov(points.T))
    projection = points @ vec[:, -1]
    return s.from_grid(points[[projection.argmin(), projection.argmax()]])


def run():
    images = s.photographs(ROOT / "environment/assets")
    optimum = json.loads((ROOT / "tests/gt.json").read_text())["probe"]
    result = []
    for cone in (False, True):
        vol, inside = s.envelope(s.reconstruct(images, cone=cone))
        for level in [.0028, .00336, .00392, .00476, .005]:
            field = s.distance(vol, inside, level)
            for method in (major_axis, s.pair_search):
                try:
                    line = method(field)["probe"]
                    score = measure(line, optimum)
                except (ValueError, IndexError):
                    line, score = None, {"reward": 0}
                result.append(dict(cone=cone, level=level, method=method.__name__,
                                   line=line, **score))
    return result


if __name__ == "__main__":
    rows = run()
    print(json.dumps(rows, indent=2))
