"""Single-band reconstruction of a lensed spiral. Only field.png and the public seeds are used."""

import json
import os
from itertools import combinations
from pathlib import Path

import cv2 as cv
import numpy as np
from scipy.ndimage import map_coordinates, maximum_filter
from scipy.spatial.distance import cdist


from scipy.cluster.hierarchy import fcluster, linkage

cv.setNumThreads(1)

# Observations transcribed from the prompt. SKIP is zero-based.
SEEDS = np.array(
    [
        [354, 656],
        [327, 611],
        [120, 870],
        [197, 808],
        [373, 637],
        [973, 150],
        [880, 161],
        [77, 865],
        [305, 599],
        [175, 872],
        [870, 166],
        [897, 134],
        [936, 99],
    ]
)
SKIP = 7
SCALE = 0.030


def read_image(root):
    raw = (root / "field.png").read_bytes()
    a = cv.imdecode(np.frombuffer(raw, np.uint8), cv.IMREAD_UNCHANGED)
    return 0.004 * np.sinh((a.astype(float) - 16500) / 7100)


def blur(a, s):
    return cv.GaussianBlur(a, (0, 0), s)


def layer(a, s=1.75):
    # Attenuate the broad foreground halo and stabilize local contrast.
    return 0.1 * (blur(a, s) - blur(a, s * 3.5)) / np.sqrt(0.008 + np.abs(blur(a, 3)))


def maxima(w, threshold):
    y, x = np.where((w == maximum_filter(w, 7)) & (w > threshold))
    order = np.argsort(-w[y, x])
    return np.column_stack((x[order], y[order])), w[y[order], x[order]]


def amplitude(w, x):
    i, j = np.rint(x).astype(int).T
    return maximum_filter(w, 5)[j, i]


def groups():
    # Recover the groups from the prompt coordinates. The three clouds are
    # well separated compared with their internal widths.
    z = fcluster(linkage(SEEDS, "complete"), 3, criterion="maxclust")
    clusters = [np.where(z == i)[0] for i in range(1, 4)]
    return sorted(clusters, key=lambda g: SEEDS[g, 0].mean())


def nuclei(w):
    p, v = maxima(w, 0.00048)
    centers = np.array([SEEDS[g].mean(0) for g in groups()])
    score = v[:, None] / (1 + (cdist(p, centers) / 50) ** 2)
    return p[score.argmax(0)]


def lens_axis(image, center, sigma=16):
    # The two strongest diffuse foreground concentrations on opposite
    # sides of B suggest an axis for the repeat images. Search for the
    # larger lens inside the outer arc and the smaller one near the inner.
    p, _ = maxima(blur(image, sigma), 0.004)
    delta = p - center
    r = np.linalg.norm(delta, axis=1) * SCALE
    far = delta[(r >= 3.5) & (r < 9)][0]
    near = delta[(r > 0.75) & (r < 3.5) & (delta @ far < 0)][0]
    axis = far / np.linalg.norm(far) - near / np.linalg.norm(near)
    return axis / np.linalg.norm(axis)


def reverse_map(y, x, z):
    q = z @ y.T
    v = y @ y.T
    return (0.9**2 * q + 0.003**2 * q**2) @ np.linalg.solve(
        0.9**2 * v + 0.003**2 * v**2 + 2.3**2 * np.eye(len(y)), x
    )


def bootstrap(w, cores, scatter, log, blend):
    # No matching anchor pair is given. Use the compact view C to
    # initialize the other two maps from unlabeled peak constellations.
    # Test successively longer lists so a bright interloper need not
    # corrupt every solution. Check agreement on whole arms.
    p, val = maxima(w, 0.00048)
    ref = SEEDS.astype(float)
    ids = groups()
    zone = np.linalg.norm(p - cores[2], axis=1)
    extent = np.linalg.norm(SEEDS[ids[2]] - cores[2], axis=1).max()
    use = (zone > 9) & (zone < 1.25 * extent)
    base = p[use] - cores[2]
    flux = val[use]
    grid = np.arange(-60, 61, 2)
    offset = np.stack(np.meshgrid(grid, grid), -1).reshape(-1, 2)
    radii = np.linalg.norm(offset, axis=1)
    offset = offset[(radii > 8) & (radii < 61)]
    coords = offset + cores[2]
    u = np.arcsinh(w[coords[:, 1], coords[:, 0]] / 0.0014).clip(-1.2, 2)
    for j, center in enumerate(cores[:2]):
        close = np.linalg.norm(p - center, axis=1)
        allowed = (close > 8) & (close < 150) & (val < 0.016) & (val > 0.0011)
        z = SEEDS[ids[j]] - center
        fits = []
        for n in range(6, 13):
            x = base[:n]
            try:
                y, _ = assignments(
                    x, flux[:n], p[allowed] - center, val[allowed], scatter
                )
            except RuntimeError:
                continue
            warp = (
                kernel(offset, x) @ np.linalg.solve(kernel(x, x) + 9 * np.eye(n), y)
                + center
            )
            sampled = map_coordinates(w, (warp[:, 1], warp[:, 0]), order=1)
            v = np.arcsinh(sampled / 0.0014).clip(-1.2, 2)
            corr = np.corrcoef(u, v)[0, 1]
            q = reverse_map(y, x, z)
            dist = cdist(z, y)
            direct = dist.min(axis=1) < 4
            q[direct] = x[dist.argmin(axis=1)[direct]]
            fits.append((n, corr, q + cores[2]))
        best = max(score for _, score, _ in fits)
        ref[ids[j]] = np.median(
            [p0 for _, score, p0 in fits if score > 0.65 * best], axis=0
        )
        if log is not None:
            log["bootstrap_" + "AB"[j]] = {
                n: round(float(score), 4) for n, score, _ in fits
            }
    # Combine the warp prediction with a local intensity measurement.
    for i in np.concatenate(ids[:2]):
        dist = np.linalg.norm(p - ref[i], axis=1)
        local = dist < 12
        if local.any():
            score = val[local] * np.exp(-0.5 * (dist[local] / 4) ** 2)
            ref[i] = (1 - blend) * ref[i] + blend * p[local][score.argmax()]
    return ref


def kernel(x, y):
    # A Taylor approximation to the local lens map, allowing a change in
    # shear across a view. Dots squared include all quadratic cross terms.
    d = x @ y.T
    return 1.6**2 * d + 0.012**2 * d * d


def assignments(x, amp, y, obs, scatter):
    # Each Cholesky innovation adds a nonnegative residual. Keep a bounded
    # set of assignments with distinct target peaks in order of total cost.
    n = len(x)
    precision = np.linalg.inv(np.linalg.cholesky(kernel(x, x) + 9 * np.eye(n)))
    penalty = (np.log(obs[None, :] / amp[:, None] / 1.2) / scatter) ** 2
    ind = np.empty((1, 0), int)
    cost = np.zeros(1)
    for j, w in enumerate(precision):
        est = -w[:j] @ y[ind] if j else np.zeros((1, 2))
        trial = cost[:, None] + penalty[j] + cdist(est, y * w[j], "sqeuclidean")
        trial[np.arange(len(trial))[:, None], ind] = np.inf
        a, b = np.where(trial < 42)
        if len(a) == 0:
            raise RuntimeError("No feasible main-view match")
        cost = trial[a, b]
        ind = np.column_stack([ind[a], b])
        if len(cost) > 15000:
            keep = cost.argsort()[:15000]
            cost, ind = cost[keep], ind[keep]
    # The reverse warp into the compact reference should also be smooth.
    h = y[ind]
    dots = h @ h.transpose(0, 2, 1)
    cov = 0.9**2 * dots + 0.003**2 * dots**2 + 2.3**2 * np.eye(n)
    reverse = np.linalg.solve(cov, np.broadcast_to(x, h.shape))
    cost += 0.85 * np.sum(reverse * x, axis=(1, 2))
    return h[cost.argmin()], cost


def main_images(w, cores, compact, scatter, log):
    ref = compact - cores[2]
    power = amplitude(w, compact)
    anchors = np.argsort(-power)[:10]
    x = ref[anchors]
    transfer = np.linalg.solve(kernel(x, x) + 9 * np.eye(len(x)), kernel(x, ref)).T
    p, v = maxima(w, 0.0011)
    fine, amp = maxima(w, 0.00075)
    views = []
    for name, center in zip("AB", cores[:2]):
        r = np.linalg.norm(p - center, axis=1)
        keep = (r > 8) & (r < 150) & (v < 0.016)
        y, cost = assignments(x, power[anchors], p[keep] - center, v[keep], scatter)
        pred = transfer @ y + center
        pred[anchors] = y + center
        # Resolve blended features from unused peaks near the transferred
        # location. When a foreground object erases a peak, use the warp.
        free = np.min(cdist(fine, pred[anchors]), axis=1) > 5
        for i in np.delete(np.arange(len(ref)), anchors):
            dist = np.linalg.norm(fine - pred[i], axis=1)
            local = free & (dist < 15)
            if local.any():
                weights = np.exp(-0.5 * (dist[local] / 6) ** 2) * amp[local]
                pred[i] = np.average(fine[local], axis=0, weights=weights)
        views.append(pred)
        if log is not None:
            log[name] = (len(cost), np.sort(cost)[:2].tolist())
    return np.array(views)


def membership(views, cores, compact, axis, sign, n, weight):
    # A partial arc repeats a compact arm segment. Give preference to
    # segments extending from B towards the observed secondary image.
    groups = np.array(list(combinations(range(len(compact)), n)))
    along = sign * ((views[1] - cores[1]) @ axis)
    width = np.mean(
        [
            np.linalg.norm(np.std(z[groups], axis=1), axis=1)
            for z in [views[0], views[1], compact]
        ],
        axis=0,
    )
    cost = width - weight * along[groups].mean(1)
    return groups[cost.argmin()], cost


def sector(p, center, axis, name):
    offset = p - center
    r = np.linalg.norm(offset, axis=1) * SCALE
    if name == "D":
        return (r >= 5) & (r <= 9) & (offset @ axis > 0.65 * r / SCALE)
    return (r >= 1.5) & (r <= 3.5) & (offset @ axis < -0.65 * r / SCALE)


def propose_arc(w, views, compact, center, axis, name, ids):
    # Estimate each feature's contrast from the less contaminated A and C.
    p, v = maxima(w, 0.00032)
    good = sector(p, center, axis, name)
    p, v = p[good], v[good]
    av = amplitude(w, views[0])
    ids = ids[np.argsort(-av[ids])]
    a, b = views[:, ids]
    n = len(ids)
    flux = np.sqrt(av[ids] * amplitude(w, compact[ids]))
    # D is extended, E is compressed. Separation vectors in a short
    # segment of the arc should turn smoothly and spacing should persist.
    sign, gain, ma, mb = (1, 1.1, 1.0, 1.9) if name == "D" else (-1, 0.65, 0.6, 1.0)
    vec = sign * (p[None] - b[:, None])
    theta = np.arctan2(vec @ np.array([axis[1], -axis[0]]), vec @ axis)
    unary = (np.log(v[None, :] / flux[:, None] / gain) / 0.58) ** 2 + (
        (theta) / 0.48
    ) ** 2
    idx = np.empty((1, 0), int)
    cost = np.zeros(1)
    dist = np.maximum(cdist(p, p), 0.01)
    for i in range(n):
        trial = cost[:, None] + unary[i]
        for k in range(i):
            da = np.linalg.norm(a[i] - a[k]) * ma
            db = np.linalg.norm(b[i] - b[k]) * mb
            pair = (np.log(dist / da) / 0.4) ** 2 + (np.log(dist / db) / 0.52) ** 2
            pair += ((theta[i, :, None] - theta[k, None, :]) / 0.12) ** 2
            pair[dist < 6] = np.inf
            trial += pair.T[idx[:, k]] / (n - 1)
        m, k = np.where(trial < 48)
        idx = np.column_stack([idx[m], k])
        cost = trial[m, k]
        if len(cost) > 10000:
            order = cost.argsort()[:10000]
            cost, idx = cost[order], idx[order]
    order = cost.argsort()[:480]
    return ids, p[idx[order]], cost[order], len(cost)


def compare_patches(g, views, compact, ids, choices):
    # Five tie points give an overdetermined local affine fit. Compare the
    # fine structure under that fit, in addition to geometric residuals.
    xy = np.arange(-13, 14, 2)
    off = np.stack(np.meshgrid(xy, xy), axis=-1).reshape(-1, 2)
    contrast = np.arcsinh(layer(g, 1.6) / 0.0017).clip(-2, 2.1)

    def norm(q):
        v = map_coordinates(contrast, (q[..., 1], q[..., 0]), order=1)
        v -= v.mean(-1, keepdims=True)
        return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)

    y = choices - choices.mean(1, keepdims=True)
    corr = reg = 0
    for image in [views[0], views[1], compact]:
        a = image[ids]
        dx = a - a.mean(0)
        mat = np.linalg.pinv(dx) @ y
        src = norm(a[:, None, :] + off[None, :, :])
        dst = norm(choices[:, :, None, :] + (off @ mat)[:, None, :, :])
        corr += (src * dst).sum((1, 2))
        ratio = np.linalg.svd(mat, compute_uv=False)
        reg += np.sum((dx @ mat - y) ** 2, axis=(1, 2)) / 5**2
        reg += 0.65 * np.log(ratio[:, 0] / np.maximum(0.001, ratio[:, 1])) ** 2
    return reg / 3, corr / 3


def predict(
    image,
    log=None,
    scatter=0.37,
    weight=1.0,
    texture=11.0,
    smooth=(2.0, 1.2),
    blend=0.5,
    axis_scale=16.0,
):
    w = layer(image)
    cores = nuclei(w)
    axis = lens_axis(image, cores[1], axis_scale)
    ref = bootstrap(w, cores, scatter, log, blend)
    views = main_images(w, cores, ref, scatter, log)
    ids = groups()
    if log is not None:
        log["axis"] = axis.tolist()
        log["seed_errors"] = [
            np.linalg.norm(v[g] - SEEDS[g], axis=1).round(3).tolist()
            for v, g in zip(views, ids)
        ]
    for v, g in zip(views, ids):
        v[g] = SEEDS[g]
    out = {}
    for name, known, q in zip("ABC", ids, [*views, ref]):
        out[name] = [
            [i + 1, *np.rint(point).astype(int).tolist()]
            for i, point in enumerate(q)
            if i not in known and not (name == "B" and i == SKIP)
        ]
    for name, sg, n, sigma in zip("DE", [1, -1], [3, 5], smooth):
        group, mcost = membership(views, cores, ref, axis, sg, n, weight)
        rows, choices, base, total = propose_arc(
            layer(image, sigma), views, ref, cores[1], axis, name, group
        )
        loss = base.copy()
        if name == "E":
            reg, corr = compare_patches(image, views, ref, rows, choices)
            loss += reg - texture * corr
        winner = int(loss.argmin())
        out[name] = [
            [int(i + 1), int(q[0]), int(q[1])] for i, q in zip(rows, choices[winner])
        ]
        if log is not None:
            log[name] = dict(
                member_costs=np.sort(mcost)[:2].tolist(),
                count=total,
                rescored=len(base),
                winner_initial_rank=winner + 1,
                two_best=np.sort(loss)[:2].tolist(),
                top_rows=rows,
                candidates=choices[loss.argsort()[:3]],
            )
    return out


if __name__ == "__main__":
    wd = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    (wd / "answer.json").write_text(
        json.dumps(predict(read_image(wd))), encoding="utf-8"
    )
