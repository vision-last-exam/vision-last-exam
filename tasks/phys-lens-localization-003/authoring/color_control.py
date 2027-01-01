"""Optional ablation on archived flux samples. No extra images are rendered."""

from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from urllib.request import urlretrieve
import sys

from render import (
    ASSETS,
    BASE,
    CAT,
    CENTER,
    ORIGIN,
    R,
    SCIENCE,
    HERE,
    Path,
    digest,
    fetch,
    fits,
    np,
    WCS,
    project,
    json,
)
from cv_baselines_fail import KEY, aperture, detect, read, unit, norm, A

# Other DR1 files in the v2 manifest, solely for a matched six-band control.
CONTROL = {
    "090": "691887a61e12ed60e013361fc7657e56518227fb4b8dc4928b21cdc640ad71f3",
    "277": "f9b5766b785d257106cf7b0a8b773743eaa742c4375aa82c3c81148d42e6c95d",
    "356": "d32d8e87fde7a0d16e220cec4b7262796afbb471997f97ff952ab560f4788989",
}


def run(cache):
    fetch(cache, [CAT, SCIENCE[0]])
    w = WCS(fits.getheader(cache / SCIENCE[0]))
    cat = fits.getdata(cache / CAT)
    tree = cKDTree(project(w.all_world2pix(np.column_stack([cat["RA"], cat["DEC"]]), 0)))
    cube = read(ASSETS)
    q = detect(cube)
    dist, idx = tree.query(q)
    valid = (dist < 5) & (cat["FLUX_RADIUS"][idx] > 0.1) & (cat["Z_ML"][idx] > 0)
    for flag in ("FLAG_GAIA", "FLAG_POINTSRC", "FLAG_EXCLUDE", "FLAG_BCG"):
        valid &= ~cat[flag][idx]
    gt = np.vstack([A, json.loads((HERE.parent / "tests/expected.json").read_text())[KEY]])
    outside = norm(q[:, None] - gt).min(1) > 20
    y, x = np.mgrid[-3:4, -3:4]
    r = x * x + y * y <= 9
    pos = (q[:, None] + np.stack([x[r], y[r]], 1) - ORIGIN) @ R + CENTER
    f = aperture(cube, q)[0]
    other = []
    for b, sha in CONTROL.items():
        name = SCIENCE[0].replace("f150w", "f" + b + "w")
        if not (cache / name).exists():
            urlretrieve(BASE + "clu/" + name, cache / name)
        assert digest(cache / name) == sha
        raw, hdr = fits.getdata(cache / name, header=True)
        assert WCS(hdr).wcs.compare(w.wcs, cmp=1, tolerance=1.0e-10)
        assert hdr["LICENSE"] == "CC BY 4.0" and hdr["PHOTFNU"] == 1.0e-9
        coords = pos.transpose(2, 0, 1)[::-1]
        values = map_coordinates(raw, coords, order=1)
        weights = map_coordinates((raw != 0).astype("f"), coords, order=1)
        outside &= (weights > 0.99999).all(1)
        other.append(values.mean(1))
        del raw
    print("shared fully covered off-target detections", outside.sum())
    for flux in (f, np.column_stack([f, *other])):
        col = norm(unit(flux) - unit(flux[0]))
        for eps in (0.05, 0.075, 0.1):
            ok = outside & (col < eps)
            print(
                flux.shape[1],
                "bands",
                eps,
                "peaks",
                sum(ok),
                "resolved",
                len(set(idx[valid & ok])),
            )


if __name__ == "__main__":
    run(Path(sys.argv[1]))
