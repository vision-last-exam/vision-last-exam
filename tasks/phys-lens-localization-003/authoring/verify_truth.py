"""Reproduce the spectroscopy, projection, root count and color-twin audit."""

import csv
from itertools import product
import re
import sys

import fitz
from scipy.spatial import cKDTree

from render import (
    ASSETS,
    CAT,
    GOLD,
    HERE,
    SCIENCE,
    URLS,
    Path,
    WCS,
    digest,
    fetch,
    fits,
    json,
    np,
    project,
)
from lens import Lens, distance
from cv_baselines_fail import KEY, read, detect, sed, norm, ridges, template
from field import A
from solve import terms, centers, compact, peaks


def validate(cache):
    meta = fetch(cache, URLS)
    assert URLS == meta["upstream_sources"]
    for name, sha in meta["asset_sha256"].items():
        assert digest(ASSETS / name) == sha
    rows = [r.split() for r in (cache / GOLD).read_text().splitlines() if not r.startswith("#")]
    w = WCS(fits.getheader(cache / SCIENCE[0]))

    def positions(name, order):
        group = [r for r in rows if r[0].split(".")[0] == name]
        assert len(group) == 3 and all(r[-1] == "G" for r in group)
        table = {r[0]: r for r in group}
        ordered = [table[name + "." + i] for i in order]
        sky = np.array([r[1:3] for r in ordered], float)
        if name == "K41":
            assert {r[4] for r in group} == {"3.2922"}
            assert np.array_equal(sky, [r["icrs_deg"] for r in meta["positions"]])
            with fitz.open(cache / "van.pdf") as pdf:
                text = " ".join(pdf[i].get_text() for i in (18, 19)).replace(chr(8722), "-")
            found = re.findall(r"\b11([a-z])\s+(64\.\d+)\s+(-24\.\d+)\s+(\d\.\d+)", text)
            assert sorted(m[0] for m in found) == list("abc") and {m[-1] for m in found} == {
                "3.2920"
            }
            old = {m[0]: m[1:3] for m in found}
            offsets = (sky - np.array([old[i] for i in "cba"], float)) * [3287, 3600]
            assert np.ptp(offsets, axis=0).max() < 0.04
            print("ICRS minus historical (east,north) arcsec", offsets.round(4))
        return project(w.all_world2pix(sky, 0))

    obs = positions("K41", "231")
    gt = obs.round().astype(int)
    assert np.array_equal(A, gt[0]) and gt[2, 0] - gt[1, 0] >= 100
    assert np.array_equal(gt, [r["xy"] for r in meta["positions"]])
    assert {KEY: gt[1:].tolist()} == json.loads((HERE.parent / "tests/expected.json").read_text())
    print("Projected positions", obs.round(5))

    lens = Lens(cache, w)
    ray = lens.ray(obs)
    jac = lens.jacobian(obs)
    mu = 1 / np.linalg.det(jac)
    # First-order equal image-plane precision, with local magnification
    # tensors transforming each source-plane error back to image space.
    inv = np.linalg.inv(jac)
    src = np.linalg.lstsq(inv.reshape(-1, 2), (inv @ ray[..., None]).ravel(), rcond=None)[0]
    print("Dds/Ds", lens.beta, "signed magnification", mu, "source", src)
    print("back-projected rays", ray, "miss", norm(ray - src))
    assert np.array_equal(np.sign(mu), [1, -1, 1])
    roots = lens.roots(src)
    dist, ix = cKDTree(roots).query(obs)
    print("roots", roots[ix], "image offsets", dist)
    assert len(roots) == len(set(ix)) == 3 and max(dist) < 15
    assert max(norm(lens.ray(roots) - src)) < 1.0e-4
    counter_roots = roots[ix[1:]]
    mean_roots = lens.roots(ray.mean(0))
    dd, jj = cKDTree(mean_roots).query(obs)
    assert len(mean_roots) == len(set(jj)) == 3 and max(dd[1:]) < 15
    print("simple source mean, image offsets", dd)
    cat = fits.getdata(cache / CAT)
    tree = cKDTree(project(w.all_world2pix(np.column_stack([cat["RA"], cat["DEC"]]), 0)))
    dist, ix = tree.query(obs, 3)
    print("catalog neighbors", cat["SOURCE"][ix], "distance", dist)
    assert dist[1, 0] > 20 and dist[2, 0] < 1 and dist[2, 1] > 20
    assert cat["SOURCE"][ix[1, 0]] == 3101108 and abs(cat["Z_SPEC"][ix[1, 0]] - 0.4067) < 0.0001

    cube = read(ASSETS)
    print("diffuse peaks", centers(cube)[1])
    p = detect(cube)
    f = np.vstack([gt, p[1:]])
    col, raw, _ = sed(cube, f)
    bright = raw.mean(1)
    miss = norm(lens.ray(f) - src)
    d, j = tree.query(f)
    valid = (d < 5) & (cat["FLUX_RADIUS"][j] > 0.10) & (cat["Z_ML"][j] > 0)
    for flag in ("FLAG_GAIA", "FLAG_POINTSRC", "FLAG_EXCLUDE", "FLAG_BCG"):
        valid &= ~cat[flag][j]
    outside = norm(f[:, None] - gt).min(1) > 20
    wins = (col < min(col[1:3])) & (bright > max(bright[1:3])) & outside
    ids = set(j[wins & valid])
    print("forced color distances", col[:3], "brightness", bright[:3])
    print(
        "brighter and closer peaks",
        sum(wins),
        "distinct galaxies",
        len(ids),
        "minimum miss",
        min(miss[wins]),
        "resolved minimum",
        min(miss[wins & valid]),
    )
    assert len(ids) >= 80 and min(miss[wins]) > 0.4
    with (HERE / "peak_audit.csv").open("w", encoding="utf8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(
            [
                "kind",
                "x",
                "y",
                "raw_color_distance",
                "mean_nJy",
                "source_miss_arcsec",
                "resolved_catalog_id",
                "brighter_and_closer",
            ]
        )
        for i in col.argsort():
            writer.writerow(
                [
                    "ABC"[i] if i < 3 else "scan",
                    *f[i],
                    f"{col[i]:.6f}",
                    f"{bright[i]:.6f}",
                    f"{miss[i]:.6f}",
                    cat["SOURCE"][j[i]] if valid[i] else "",
                    int(wins[i]),
                ]
            )

    n, m, parts = terms(cube)

    def best(cost):
        i, j = np.unravel_index(cost.argmin(), cost.shape)
        return np.stack([n[i], m[j]])

    c = parts.sum(0)
    winner = best(c)
    print("pixel pairs", c.size, "winner", winner, "best costs", np.sort(c.ravel())[:3])
    assert max(norm(winner - gt[1:])) < 2
    margin = np.inf
    for weights in product((0.8, 1.2), repeat=5):
        cut = np.einsum("i,ijk->jk", weights, parts)
        assert np.array_equal(best(cut), winner)
        margin = min(margin, np.partition(cut.ravel(), 1)[1] - cut.min())
    print("32 weight corners, minimum margin", margin)
    assert margin > 0
    q, _ = template(cube, p)
    r, _ = ridges(cube)
    candidates = np.unique(np.vstack([p, q, r, n, m]), axis=0)
    outsider = candidates[norm(candidates[:, None] - gt).min(1) > 15]
    other = norm(lens.ray(outsider) - src)
    print(
        "unique locations",
        len(candidates),
        "nearest outsider",
        outsider[other.argmin()],
        other.min(),
    )
    assert max(norm(ray - src)) < 0.4 < min(other)
    # A denser single-scale scan also detects substructure near A and B.
    fine = peaks(compact(cube))
    all_pts = np.unique(np.vstack([candidates, fine]), axis=0)
    outside = all_pts[norm(all_pts[:, None] - gt).min(1) > 15]
    close = outside[norm(lens.ray(outside) - src) < 0.4]
    print("expanded scan", len(all_pts), "close rays", close)
    print("offsets from nearest model root", cKDTree(roots).query(close)[0])
    # A is fixed. Only the two counter-image branches are unknown.
    assert min(cKDTree(counter_roots).query(close)[0]) > 15
    # Refit a common source independently for each saddle/outer pair.
    # Also include the two bright, resolved residuals found by evidence.py.
    sites = np.unique(np.vstack([all_pts, [1320, 1505], [1639, 457]]), axis=0)
    sites = sites[norm(sites - A) > 40]
    major = centers(cube)[1]
    transverse = (major[0] - major[1])[::-1] * [-1, 1]
    positive = np.linalg.det(lens.jacobian(sites)) > 0
    saddles = sites[~positive]
    outer = sites[
        positive & (((sites - major[0]) @ transverse) * ((A - major[0]) @ transverse) < 0)
    ]
    left, right = lens.ray(saddles), lens.ray(outer)
    fixed = lens.ray(A[None])[0]
    best_in = best_out = (np.inf, None)
    count = 0
    for point, vec in zip(saddles, left):
        allowed = (outer[:, 0] != point[0]) & (norm(outer - point) > 30)
        count += int(allowed.sum())
        # Sum of squared distances to a freely fitted mean equals 1/3
        # of the sum of the three squared pairwise distances.
        scatter = np.sqrt(
            (norm(right - vec) ** 2 + norm(right - fixed) ** 2 + norm(vec - fixed) ** 2) / 3
        )
        hit = (norm(point - gt[1]) <= 15) & (norm(outer - gt[2]) <= 15)
        for ok in (True, False):
            mask = allowed & (hit == ok)
            if not mask.any():
                continue
            k = np.where(mask, scatter, np.inf).argmin()
            result = (float(scatter[k]), [point.tolist(), outer[k].tolist()])
            if ok:
                best_in = min(best_in, result)
            else:
                best_out = min(best_out, result)
    print("pairwise refits", count, "best accepted", best_in, "best rival", best_out)
    assert best_in[0] < best_out[0]
    for k, z in [("K6a", 1.895), ("K6d", 1.895), ("K11", 2.0881)]:
        lens.beta = 1 - distance(0.396) / distance(z)
        arc = positions(k, "123")
        rays = lens.ray(arc)
        mag = 1 / np.linalg.det(lens.jacobian(arc))
        print(
            k, arc.round(2), "ray scatter", norm(rays - rays.mean(0)).round(4), "mu", mag.round(2)
        )
        assert max(norm(rays - rays.mean(0))) < 0.12 and mag[0] * mag[1] < 0


if __name__ == "__main__":
    validate(Path(sys.argv[1]))
