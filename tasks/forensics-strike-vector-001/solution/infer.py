"""Extract candidate fracture faces from two-light relief photographs."""

from pathlib import Path
import csv
import json
import itertools
import sys
import numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree
from PIL import Image


def views(root):
    for row in list(csv.reader((root / "pitch.csv").open()))[1:]:
        k = int(row[0])
        h = float(row[1])
        for dim, letter in enumerate("xy"):
            for suffix, sign in (("lo", -1), ("hi", 1)):
                a = np.asarray(Image.open(root / f"F{k:03}_{letter}_{suffix}.png"))
                yield k, letter + suffix, h, dim, sign, a


def slopes(img, sign):
    # Two calibrated dot products plus unit normal.
    # Of the two candidates prefer the one facing the viewer more directly.
    a, b = np.split(img.astype(float) * (np.sqrt(2) / 255), 2, axis=1)
    # nx=a-nz, ny=b-nz. Three times nz^2 - 2(a+b) nz + a^2+b^2-1 = 0.
    discrim = (a + b) ** 2 - 3 * (a * a + b * b - 1)
    z = (a + b + np.sqrt(np.maximum(discrim, 0))) / 3
    good = (a > 0) & (b > 0) & (discrim >= -0.02) & (z > 0.1)
    g = np.zeros((*z.shape, 2), float)
    for j, q in enumerate([a, b]):
        g[:, :, j][good] = -sign * (q[good] - z[good]) / z[good]
    return g, good


def reconstruct(rr, cc, g, h, dim):
    from scipy.sparse import coo_matrix
    from scipy.sparse.linalg import spsolve

    # Each edge integrates one measured slope in the image plane.
    idx = np.full(g.shape[:2], -1)
    idx[rr, cc] = np.arange(len(rr))
    end = idx[rr[:, None] + [0, 1], cc[:, None] + [1, 0]]
    first, direction = np.where(end >= 0)
    second = end[first, direction]
    rhs = g[rr[first], cc[first], direction]
    m = len(rhs)
    r = np.arange(m)
    M = coo_matrix(
        (np.r_[-np.ones(m), np.ones(m)], (np.r_[r, r], np.r_[first, second])),
        shape=(m, len(rr)),
    ).tocsr()[:, 1:]
    z = np.r_[0, spsolve(M.T @ M, M.T @ rhs)]
    return np.roll(np.column_stack((z, cc - 85.5, rr - 85.5)), dim, axis=1) * h


def repair(g, valid, eps):
    # at a Lambertian graph cell the two discrete mixed derivatives agree.
    x, y = g[:, :, 0], g[:, :, 1]
    curl = x + np.roll(y, -1, 1) - y - np.roll(x, -1, 0)
    ok = (np.abs(curl) <= eps) & valid & np.roll(valid, -1, 0) & np.roll(valid, -1, 1)
    return valid & (ok | np.roll(ok, 1, 0) | np.roll(ok, 1, 1))


def find(a, h, dim, sign, limit=1.1, eps=2 * np.sqrt(2) / 255):
    g, valid = slopes(a, sign)
    s = np.hypot(g[:, :, 0], g[:, :, 1])
    u = np.abs(g[:, :, 0 if dim else 1])
    inside = repair(g, valid, eps) & (s < limit) & (u < 0.8)
    inside = nd.binary_opening(inside, iterations=1)
    lab, count = nd.label(inside)
    for j in range(1, count + 1):
        rr, cc = np.where(lab == j)
        if len(rr) * h * h < 1.5:
            continue
        p = reconstruct(rr, cc, g, h, dim)
        center = p.mean(0)
        w, Q = np.linalg.eigh(np.cov(p.T))
        T = Q[:, ::-1].copy()
        if T[dim, 2] * sign < 0:
            T[:, 2] *= -1
        if np.linalg.det(T) < 0:
            T[:, 1] *= -1
        q = (p - center) @ T
        span = np.ptp(q, axis=0)
        yield p, center, T, q, span, len(rr) * h * h


def facets(root, eps=2 * np.sqrt(2) / 255):
    result = []
    for k, name, h, dim, sign, a in views(root):
        for p, center, T, q, span, area in find(a, h, dim, sign, eps=eps):
            result.append((k, name, h, p, center, T, q, span, area))
    return result


def compare(f, g):
    """Compare relief and bidirectional overlap, trying both proper seam orientations."""
    k, _, h, _, _, _, a, sa, aa = f
    l, _, pitch, _, _, _, b, sb, ab = g
    if (
        k == l
        or min(aa, ab) < 0.45 * max(aa, ab)
        or abs(sa[0] - sb[0]) > 0.35 * max(sa[0], sb[0])
    ):
        return []
    out = []
    tree = cKDTree(a[:, :2])
    for rot in ([1, -1, -1], [-1, 1, -1]):
        x = b * rot
        dst = cKDTree(x[:, :2])
        d, j = dst.query(a[:, :2])
        e, i = tree.query(x[:, :2])
        r = np.r_[a[:, :2], x[:, :2]]
        z = np.r_[a[:, 2], a[i, 2]]
        w = np.r_[x[j, 2], x[:, 2]]
        u = np.r_[d, e]
        keep = u < 1.3 * max(h, pitch)
        M = np.column_stack((np.ones(len(r)), r))
        zw = np.column_stack((z, w))
        for _ in range(3):
            res = zw - M @ np.linalg.lstsq(M[keep], zw[keep], rcond=None)[0]
            err = np.abs(res[:, 0] - res[:, 1])
            if keep.sum() > 6:
                keep = keep & (err < max(0.035, np.percentile(err[keep], 93)))
        if keep.sum() < 5:
            continue
        sim = np.corrcoef(res[keep].T)[0, 1]
        out.append(
            (
                k,
                l,
                rot[0],
                sim,
                float(np.mean(keep)),
                float(np.median(err)),
                min(aa, ab),
            )
        )
    return out


def solve(fs):
    records = []
    for i, j in itertools.combinations(range(len(fs)), 2):
        for row in compare(fs[i], fs[j]):
            records.append((*row, i, j))
    return records


def paired_features(fs, records):
    data = np.asarray([[p[7][0], p[7][1], p[8], p[5][2, 2]] for p in fs])
    table = np.asarray(records)
    f, g = data[table[:, -2].astype(int)], data[table[:, -1].astype(int)]
    logshape = np.sum(np.abs(np.log(f[:, :3] / g[:, :3])), axis=1)
    tilt = f[:, 3] ** 2 + g[:, 3] ** 2
    return logshape, tilt


def rank(records, fs, floor=0.01, shape_penalty=2, tilt_penalty=1, components=None):
    best = {}
    logshape, tilt = paired_features(fs, records) if components is None else components
    weights = np.exp(-shape_penalty * logshape - tilt_penalty * tilt)
    for row, weight in zip(records, weights):
        k, l, flip, cor, ratio, gap, area, i, j = row
        value = weight * max(0, cor) * np.sqrt(area) * ratio / (floor + gap)
        if (k, l) not in best or best[k, l][0] < value:
            best[k, l] = (value, row)
    order = sorted(best.values(), reverse=True)
    pairs = []
    used = set()
    for value, row in order:
        k, l = row[:2]
        if k not in used and l not in used:
            pairs.append((k, l))
            used.update((k, l))
            if len(pairs) == 2:
                break
    return sorted(pairs), order


def end_width(root, k, name, h, extent):
    # Projected thickness at the free end away from the fracture.
    axis = name[0]
    view = "y" if axis == "x" else "x"
    a = np.asarray(Image.open(root / f"F{k:03}_{view}_hi.png"))
    visible = (a > 0).reshape(172, 2, 172).any(1)
    profile = visible.sum(1 if axis == "x" else 0) * h
    profile = profile[profile > 0]
    if name.endswith("lo"):
        profile = profile[::-1]
    inside = (np.arange(len(profile)) + 0.5) * h < extent
    return float(np.median(profile[inside]))


def direct(root, fs, chosen, ranking, extent=3.0):
    result = []
    for u, v in chosen:
        row = next(row for s, row in ranking if row[:2] == (u, v))
        first, second = row[-2:]
        sizes = [end_width(root, *fs[i][:3], extent) for i in [first, second]]
        print("Free ends", extent, u, v, np.round(sizes, 3))
        result.append([u, v] if sizes[0] > sizes[1] else [v, u])
    return sorted(result)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    fs = facets(root)
    pairs, ranking = rank(solve(fs), fs)
    result = json.dumps({"pairs": direct(root, fs, pairs, ranking)})
    for score, row in ranking[:5]:
        k, l, flip, cor, ratio, gap, area, i, j = row
        print(k, l, fs[i][1], fs[j][1], score, ratio, gap, cor)
    print(result)
    if "--write" in sys.argv:
        (root / "answer.json").write_text(result + "\n")
