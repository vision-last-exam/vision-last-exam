"""Run after rivals.py. Pass the source 1ulmin folder as argument."""

from pathlib import Path
import numpy as np, ast, tifffile, json, sys
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.spatial.transform import Rotation
from scipy.spatial.distance import cdist

source = Path(sys.argv[1])
au = Path("authoring")
p = np.loadtxt("environment/assets/tracers.csv", skiprows=1, delimiter=",")[:, :3]
rot = json.loads((au / "fits.json").read_text())
n = (cdist(p, p) < 4).sum(1)
w = n**-0.65
w /= w.sum()
s = next(
    l for l in (au / "rivals.log").read_text().splitlines() if l.startswith("10 0.65 ")
)
fits = ast.literal_eval(s.split(" ", 2)[-1])
fn = [i for i in range(34) if i not in [0, 8]]
images = np.stack(
    [
        tifffile.imread(source / "background_projections" / f"proj_{25 * i:06}.tif")[
            298:650, 104:456
        ]
        for i in fn
    ]
).astype(float)
maps = gaussian_filter(images, (0, 1, 1)) - gaussian_filter(images, (0, 10, 10))
maps /= maps[:, :, 28:-28].std((1, 2), keepdims=True)


def score(k):
    x, y, z = (Rotation.from_quat(rot[k]).apply(p) + fits[k][2:]).T
    return np.array(
        [
            map_coordinates(
                m,
                [175.5 + 2 * z, 175.5 + 2 * (np.cos(theta) * x + np.sin(theta) * y)],
                order=1,
            )
            @ w
            for m, theta in zip(maps, np.array(fn) * np.pi / 17)
        ]
    )


scores = {k: score(k) for k in fits}
print("mean scores", {k: round(float(a.mean()), 5) for k, a in scores.items()})
print(
    "views favouring initial B over initial A",
    int(sum(scores["b"] > scores["a"])),
    "of",
    len(fn),
)
