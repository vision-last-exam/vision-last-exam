"""Recover optical sampling sites, calibrate the stage and restore textile survey grids."""

import csv
import itertools
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np


def read(path):
    with path.open() as f:
        return list(csv.reader(f))[1:]


def measurements(pic, queries):
    """Return all possible centers for each reading without imposing grid geometry."""
    green = cv2.imread(str(pic))[:, :, 1]
    (H, W) = green.shape
    level = green[22 : H - 22 : 2, 22 : W - 22 : 2].astype(np.int16)
    nx = level.shape[1]
    sig = []
    for r in (1, 2, 4, 7, 13, 22):
        w = 2 * r + 1
        im = cv2.boxFilter(green, cv2.CV_32S, (w, w), normalize=False)
        value = ((im[22 : H - 22 : 2, 22 : W - 22 : 2] + w * w // 2) // (w * w)).astype(
            np.int16
        )
        sig.append((level - value).ravel())
        level = value
    index = {}
    for k, q in queries.items():
        idx = np.flatnonzero(np.abs(sig[0] - q[0]) <= 2)
        for c in range(1, 6):
            idx = idx[np.abs(sig[c][idx] - q[c]) <= (2 if c < 3 else 1)]
        index[k] = np.stack((22 + 2 * (idx % nx), 22 + 2 * (idx // nx)), axis=1).astype(
            np.int32
        )
    return index


def orientations():
    for flip, u, v in itertools.product((1, -1), repeat=3):
        m = np.diag([u, v])
        yield (m if flip > 0 else m[::-1])


def bounded(A, k, axis):
    # Intersect necessary step bounds from all assigned coefficients on this axis.
    lo = np.full(2, -(10**9), dtype=np.int64)
    hi = -lo
    for i, v in A.items():
        cen = v.copy()
        cen[axis] += 56 * (k - i)
        w = 12 * abs(k - i)
        lo = np.maximum(lo, cen - w)
        hi = np.minimum(hi, cen + w)
    return (lo, hi)


def plan(mask):
    """All signed axis frames and all possible grid locations for a trusted reading."""
    rc = np.array(mask)
    frames = np.array(list(orientations()))
    steps = (rc[None, :, ::-1] - rc[:, None, ::-1]) @ np.eye(2, dtype=int)
    displacements = steps[None, :, :, :] @ frames[:, None, :, :].transpose(0, 1, 3, 2)
    code = (displacements[..., 0] + 5) * 11 + displacements[..., 1] + 5
    return frames, code


def anchors(mask, points, totals):
    ids = sorted(points, key=lambda i: len(points[i]))
    coords = np.vstack([points[k] for k in ids])
    source = np.repeat(ids, [len(points[k]) for k in ids])
    frames, code = plan(mask)
    # All possible lattice displacements under a signed permutation.
    delta = np.array(list(itertools.product(range(-5, 6), repeat=2)))
    length = np.abs(delta).sum(axis=1)
    slack = 12 * length + 4 * (length % 2)
    for rank, key in enumerate(ids[:2]):
        for p in points[key]:
            totals["pixel_anchors"] += 1
            diffs = coords - p
            # No grid displacement can exceed this loose bound on either axis.
            keep = (np.abs(diffs).max(axis=1) <= 404) & (source != key)
            if rank:
                keep &= source != ids[0]
            loc, owner = diffs[keep], source[keep]
            if len(np.unique(owner)) < 16:
                continue
            # Sparse binary relations from necessary displacement bounds. A
            # candidate intersection can carry at most one measurement.
            near = np.abs(loc[:, 0] - 56 * delta[:, 0, None]) <= slack[:, None]
            near &= np.abs(loc[:, 1] - 56 * delta[:, 1, None]) <= slack[:, None]
            possible = np.zeros((121, 19), bool)
            v, j = np.nonzero(near)
            possible[v, owner[j]] = True
            possible[60, :] = False
            allowed = possible[code]
            good = (allowed.any(axis=2).sum(axis=2) >= 16) & (
                allowed.any(axis=3).sum(axis=2) >= 16
            )
            for frame, i in np.argwhere(good):
                a = mask[i]
                M = frames[frame]
                totals["coarse"] += 1
                rel = allowed[frame, i]
                if not matching(rel):
                    continue
                totals["matched"] += 1
                catalog = {}
                for k, cell in enumerate(mask):
                    if k == i:
                        continue
                    use = near[code[frame, i, k]]
                    catalog[cell] = np.column_stack(((loc[use] + p) @ M, owner[use]))
                yield a, M, p @ M, key, catalog


def matching(available):
    """Can at least sixteen further disjoint labels be assigned?"""
    graph = [np.flatnonzero(line).tolist() for line in available if line.any()]
    taken = {}

    def place(index, visited):
        for label in graph[index]:
            if label in visited:
                continue
            visited.add(label)
            if label not in taken or place(taken[label], visited):
                taken[label] = index
                return True
        return False

    return sum(place(index, set()) for index in range(len(graph))) >= 16


def branch(nodes, rows, cols, used, bad, stats):
    stats["branches"] += 1
    if not nodes:
        if bad is None:
            return
        grid = np.array([[rows[r] + cols[c] for c in range(6)] for r in range(6)])
        yield grid, bad, int(np.flatnonzero(~used)[0])
        return
    limits = {}

    def bound(dic, i, axis):
        if i in dic:
            return dic[i], dic[i]
        if (i, axis) not in limits:
            limits[i, axis] = bounded(dic, i, axis)
        return limits[i, axis]

    rem = {}
    missing = []
    labels = np.zeros(19, bool)
    best = 1e8
    for (r, c), arr in nodes.items():
        lo1, hi1 = bound(rows, r, 1)
        lo2, hi2 = bound(cols, c, 0)
        mask = (
            (~used[arr[:, 2]])
            & (arr[:, :2] >= lo1 + lo2).all(axis=1)
            & (arr[:, :2] <= hi1 + hi2).all(axis=1)
        )
        possible = arr[mask]
        if len(possible) == 0:
            if bad is not None or missing:
                return
            missing.append((r, c))
            continue
        labels[possible[:, 2]] = True
        rem[r, c] = possible
        if r in rows or c in cols:
            if len(possible) < best:
                selected = (r, c)
                best = len(possible)
    if labels.sum() < len(nodes) - int(bad is None):
        return
    if missing:
        yield from branch(rem, rows, cols, used, missing[0], stats)
        return
    assert best < 1e8, "Disconnected"
    r, c = selected
    choices = rem.pop(selected)
    if bad is None:
        yield from branch(rem, rows, cols, used, selected, stats)
    for choice in choices:
        value = choice[:2]
        label = choice[2]
        R = rows
        C = cols
        if r not in rows:
            R = {**rows, r: value - cols[c]}
        if c not in cols:
            C = {**cols, c: value - rows[r]}
        used[label] = True
        yield from branch(rem, R, C, used, bad, stats)
        used[label] = False


ODD = (np.indices((6, 6)).sum(axis=0) % 2)[..., None]
BASE = np.array([[56, 0]] * 5 + [[0, 56]] * 5)


def complete(mask, points, shape, heads):
    stats = dict(pixel_anchors=0, coarse=0, matched=0, branches=0, solutions=0)
    solutions = []
    for a, M, p, key, catalog in anchors(mask, points, stats):
        used = np.zeros(19, bool)
        used[0] = used[key] = True
        for hu, hv in sorted(heads):
            head = np.array([hu, hv])
            # Undo the staggered optical head in local coordinates. Every
            # remaining stage step is within 12 pixels of its nominal vector.
            adjusted = {
                rc: arr - [hu, hv, 0] if sum(rc) % 2 else arr
                for rc, arr in catalog.items()
            }
            origin = p - head if sum(a) % 2 else p
            for grid, bad, bad_id in branch(
                adjusted, {a[0]: np.zeros(2, int)}, {a[1]: origin}, used, None, stats
            ):
                sensor = (grid + ODD * head) @ M.T
                if np.any(sensor < 22) or np.any(sensor >= np.array(shape) - 22):
                    continue
                steps = np.vstack((np.diff(grid[0], axis=0), np.diff(grid[:, 0], axis=0)))
                residual = steps - BASE
                lo = np.maximum(-4, residual - 8)
                hi = np.minimum(4, residual + 8)
                if np.any(lo > hi):
                    continue
                solutions.append(((hu, hv), M, grid, bad, bad_id, lo, hi, shape))
                stats["solutions"] += 1
    return solutions, stats


def restore(all_records, requests):
    # The complete optical grid, orientation and labels are unique for each
    # released record after intersecting the common head domains.
    common = set.intersection(
        *[{row[1][0] for row in items} for items in all_records.values()]
    )
    assert len(common) == 1
    head = next(iter(common))
    chosen = {}
    lo, hi = np.full((10, 2), -4), np.full((10, 2), 4)
    for name, values in all_records.items():
        valid = [v for v in values if v[1][0] == head]
        assert len(valid) == 1, name
        plate, (_, M, grid, bad, bad_id, left, right, shape) = valid[0]
        lo = np.maximum(lo, left)
        hi = np.minimum(hi, right)
        chosen[name] = plate, M, grid, bad, bad_id, shape
    assert np.array_equal(lo, hi), "Shared step calibration is not unique"
    cols = np.vstack(([0, 0], lo[:5].cumsum(axis=0)))
    rows = np.vstack(([0, 0], lo[5:].cumsum(axis=0)))
    ans = {"calibration": lo.ravel().tolist() + list(head)}
    for name, (plate, M, grid, bad, bad_id, shape) in sorted(chosen.items()):
        full = (grid - cols[None] - rows[:, None]) @ M.T
        assert (full >= 22).all() and (full < np.array(shape) - 22).all()
        targets = [requests[name][i] for i in (1, 2, 3)]
        ans[name] = [plate, bad_id, *bad, *full[bad].tolist()] + [
            j for rc in targets for j in full[rc].tolist()
        ]
    return ans


def solve(d):
    q = {
        (n, int(label)): list(map(int, v)) for n, label, *v in read(d / "readings.csv")
    }
    requests = {}
    masks = {}
    for name, k, r, c in read(d / "targets.csv"):
        requests.setdefault(name, {})[int(k)] = (int(r), int(c))
    for name, r, c in read(d / "footprint.csv"):
        masks.setdefault(name, []).append((int(r), int(c)))
    for name in masks:
        edges = [(r, c + 6) for r, c in masks[name]]
        assert len(set(edges)) == 18
        for omitted in edges:
            seen = {0}
            for _ in range(12):
                for pair in edges:
                    if pair != omitted and seen.intersection(pair):
                        seen.update(pair)
            assert len(seen) == 12, "Disconnected after deletion"
    stats = {}
    ans = {name: [] for name in requests}
    tic = time.monotonic()
    sources = {}
    for img in sorted(d.glob("*.jpg")):
        pts = measurements(img, q)
        H, W = cv2.imread(str(img), 0).shape
        sources[img.stem] = pts, (W, H)
    heads = set(itertools.product(range(-4, 5, 2), repeat=2))

    def anchors_needed(name):
        return sum(
            sum(sorted(len(pts[name, j]) for j in range(1, 19))[:2])
            for pts, _ in sources.values()
        )

    for name in sorted(masks, key=lambda n: (anchors_needed(n), n)):
        for plate, (pts, shape) in sources.items():
            points = {j: pts[name, j] for j in range(1, 19)}
            solutions, diag = complete(masks[name], points, shape, heads)
            print(name + plate, round(time.monotonic() - tic, 3), diag,
                  file=sys.stderr, flush=True)
            stats[name + plate] = dict(
                candidate_counts=[len(x) for x in points.values()],
                heads_tested=len(heads), **diag
            )
            ans[name].extend((plate, s) for s in solutions)
        heads.intersection_update({s[0] for _, s in ans[name]})
        assert heads, name
    return restore(ans, requests), stats


if __name__ == "__main__":
    results, stats = solve(Path(sys.argv[1]))
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(stats, indent=2) + "\n")
    print(json.dumps(results, indent=2))
