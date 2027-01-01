"""Verify the supplied projections, velocity table and coordinate transform against the 1ulmin files."""

from pathlib import Path
import numpy as np
import sys
from scipy.spatial.transform import Rotation
import cv2 as cv, tifffile


def build(q):
    c = np.array([279.5, 279.5, 473.5])
    xyz = q[:, 1:4][:, ::-1]
    k = np.where(np.linalg.norm(xyz - c, axis=1) <= 55)[0][0]
    delta = xyz - xyz[k]
    ix = np.where(np.linalg.norm(delta, axis=1) <= 110)[0]
    x = delta[ix[0]]
    x = x / np.linalg.norm(x)
    z = np.cross(x, delta[ix[1]])
    z = z / np.linalg.norm(z)
    basis = np.stack([x, np.cross(z, x), z], 1)
    points = delta[ix] @ basis / 2
    vel = q[ix, 6:9][:, ::-1] @ basis / 2
    return c, k, ix, xyz, basis, points, vel


def verify(src, task):
    q = np.loadtxt(
        src / "ctracks_trajectories/linked_trajectories.csv", delimiter=",", skiprows=1
    )
    c, k, idx, x, basis, p, v = build(q)
    data = np.loadtxt(
        task / "environment/assets/tracers.csv", delimiter=",", skiprows=1
    )
    assert np.max(abs(data - np.c_[p, v])) <= 0.00050001
    for j in (0, 8):
        source = tifffile.imread(
            src / "background_projections" / f"proj_{j * 25:06}.tif"
        )
        image = cv.imread(str(task / "environment/assets" / f"view{j:02}.png"), -1)
        assert np.array_equal(source[298:650, 104:456], image)
    print(k, idx[:2], len(idx))
    return {"rotation": Rotation.from_matrix(basis).as_quat().tolist()}


if __name__ == "__main__":
    print(verify(Path(sys.argv[1]), Path(__file__).resolve().parents[1]))
