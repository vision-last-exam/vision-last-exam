"""Run from the task root with the original 1ulmin directory."""

from pathlib import Path
import sys, json
import tifffile, numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial.distance import cdist
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.optimize import minimize

source = Path(sys.argv[1])
obs = np.loadtxt("environment/assets/tracers.csv", skiprows=1, delimiter=",")
pts = obs[:, :3]
fits = json.loads(Path("authoring/fits.json").read_text())
n = (cdist(pts, pts) < 4).sum(1)
weights = n**-0.65
weights /= weights.sum()
mask = tifffile.memmap(source / "util_recons/registered_mask.tif")
coarse = (
    mask[298:650, 104:456, 104:456]
    .reshape(176, 2, 176, 2, 176, 2)
    .mean((1, 3, 5))
    .astype(np.float32)
    / 255
)
soft = gaussian_filter(coarse, 1.0)
u = np.arange(-28, 29, 2)
T = np.stack(np.meshgrid(u, u, u), axis=-1).reshape(-1, 3)
T = T[np.linalg.norm(T, axis=1) <= 28]
gt = Rotation.from_quat(json.loads(Path("tests/gt.json").read_text())["rotation"])


def measure(q):
    r = Rotation.from_quat(q)
    p = r.apply(pts)
    idx = np.rint(p + 87.5).astype(np.int32) @ np.array([1, 176, 176**2])
    shift = T @ np.array([1, 176, 176**2])
    scores = soft.ravel()[idx[None, :] + shift[:, None]] @ weights

    def opt(f, x):
        def loss(t):
            pred = map_coordinates(f, (p + t + 87.5).T[::-1], order=1)
            return -(pred @ weights) + max(0, np.linalg.norm(t) - 28)

        return minimize(
            loss,
            x,
            method="Nelder-Mead",
            options={"initial_simplex": np.vstack([x, x + np.eye(3) * 0.45])},
        )

    cand = []
    for v in T[np.argsort(-scores)[:6]]:
        x = opt(soft, v)
        y = opt(coarse, x.x)
        cand.append((y.fun, y.x))
    _, v = min(cand, key=lambda x: x[0])
    xyz = (p + v) * 2 + [279.5, 279.5, 473.5]
    hit = mask[tuple(np.rint(xyz).astype(int).T[::-1])] > 0
    return dict(
        error_degrees=round(float(np.degrees((gt.inv() * r).magnitude())), 4),
        offset=v.round(4).tolist(),
        in_pore=int(hit.sum()),
        weighted_fraction=round(float(hit @ weights), 4),
    )


print(json.dumps({k: measure(q) for k, q in fits.items()}, indent=2))
