"""Joint recovery from coded radar rays and independent sounding candidates."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

TILT = np.array([1.76, 2.37, 3.08, 3.96, 5.05, 6.37, 7.95, 9.97, 12.51, 15.62, 19.52])


def wind(v, nyquist, stride=1):
    # First harmonic of a folded velocity azimuth display. Work in the local
    # ray-zero frame, where the sine coefficient is the eastward analogue.
    ray = np.deg2rad(np.arange(360))
    basis = np.stack([np.sin(ray), np.cos(ray)], axis=1)
    trial = np.deg2rad(np.arange(0, 360, 10))
    grid = (
        np.arange(0, 48, 3)[:, None, None]
        * np.stack([np.sin(trial), np.cos(trial)], axis=1)
    ).reshape(-1, 2)
    # Circular matched filters avoid treating the Nyquist seam as a zero.
    steering = np.exp((-1j * np.pi / nyquist) * (basis @ grid.T))
    with np.errstate(invalid="ignore"):
        bins = np.nanmean(
            np.exp((1j * np.pi / nyquist) * v).reshape(360, 40, 4), axis=2
        )
    bins[::stride] = np.nan_to_num(bins[::stride])
    seed = (np.nan_to_num(bins[::stride]).T @ steering[::stride]).real.argmax(axis=1)
    result = []
    counts = []
    for k in range(40):
        obs = v[::stride, 4 * k : 4 * k + 4].ravel()
        mask = np.isfinite(obs)
        counts.append(mask.sum() * stride)
        obs = obs[mask]
        b = np.repeat(basis[::stride], 4, axis=0)[mask]
        u = grid[seed[k]].copy()
        if len(obs) >= 20:
            for _ in range(6):
                eps = (obs - b @ u + nyquist) % (2 * nyquist) - nyquist
                wt = 1 / (1 + (eps / 4) ** 2)
                u += np.linalg.lstsq(b * wt[:, None], eps * wt, rcond=None)[0]
        result.append(u[0] + 1j * u[1])
    return np.array(result), np.asarray(counts)


def calc(v, p, stride):
    r = 2.5 + np.arange(40)
    el = np.deg2rad(TILT[:, None])
    ht = (np.sqrt(8494.7**2 + r * r + 2 * 8494.7 * r * np.sin(el)) - 8494.7) * 1000
    g = p[:, :, 0] + 1j * p[:, :, 1]
    ref = np.stack([np.interp(ht, np.arange(200, 5001, 100), b) for b in g]) * np.cos(
        el
    )
    costs = []
    angles = []
    for a in v:
        mx = np.nanmax(abs(a))
        q = min(t for t in [21.03, 24.26, 28.69, 30.97, 33.62] if t >= mx - 0.25)
        z, c = wind(a[:, :160], q, stride)
        w = np.clip((c - 120) / 250, 0, 1) * ((ht >= 200) & (ht <= 5000))
        ph = (np.conj(ref) * z * w).sum(2)
        err = (
            (abs(ref) ** 2 * w).sum(2) + (abs(z) ** 2 * w).sum(1) - 2 * abs(ph)
        ) / np.maximum(w.sum(1), 1)
        err[:, np.where(NYQ != max(24.26, q))[0]] = np.inf
        costs.append(err)
        angles.append(np.angle(ph, deg=True) % 360)
    return np.stack(costs, 1), np.stack(angles, 1)


NYQ = np.array([24.26] * 6 + [28.69, 30.97] + [33.62] * 3)


def close(raw, n, width=2, drop=0):
    x = raw.reshape(n, -1, raw.shape[-1])
    if drop:
        x = x[:, drop:-drop]
    m = np.isfinite(x)
    # robust spectral similarity and stationary signatures, with missing treated as separate category
    z = np.where(m, x, 0)

    # raw mean Doppler close ignoring seam outliers
    def dist(a, b, i, j):
        d = abs(a[:, None] - b[None])
        ok = i[:, None] & j[None]
        return np.where(
            ok, np.minimum(3, (d / 3) ** 2), (i[:, None] != j[None]) * 1.5
        ).sum(-1)

    penalty = dist(z[:, -1], z[:, 0], m[:, -1], m[:, 0])
    if width > 1:
        x1 = x[:, -width:]
        x2 = x[:, :width]
        m1 = np.isfinite(x1).sum(1)
        m2 = np.isfinite(x2).sum(1)
        a = np.nansum(x1, 1) / np.maximum(m1, 1)
        b = np.nansum(x2, 1) / np.maximum(m2, 1)
        penalty = penalty + dist(a, b, m1 > width / 2, m2 > width / 2) * 0.35
    np.fill_diagonal(penalty, 1e5)
    return -penalty


def rebuild(folder, width=1):
    raw = np.stack(
        [np.asarray(Image.open(folder / f"s{i:03}.png"), float) for i in range(1, 221)]
    )
    raw[raw == 0] = np.nan
    raw = (raw - 128) / 2
    cost = -close(raw, 220, width)
    rows, cols = linear_sum_assignment(cost)
    val = cost[rows, cols].sum()
    other = []
    for i, j in enumerate(cols):
        tmp = cost.copy()
        tmp[i, j] = np.inf
        other.append(tmp[linear_sum_assignment(tmp)].sum())
    print("Seam assignment margin", min(other) - val)
    groups = []
    seen = set()
    for i in range(len(raw)):
        if i in seen:
            continue
        ids = [i]
        for k in range(3):
            ids.append(cols[ids[-1]])
        if len(set(ids)) != 4 or cols[ids[-1]] != i:
            raise ValueError("Not a four-sector cover")
        seen.update(ids)
        groups.append(ids)
    groups = np.array(groups)
    return groups, raw[groups].reshape(55, 360, 240)


def diff(x):
    return (x + 45) % 90 - 45


def reconstruct(folder, anchor_id=42, width=1, stride=1):
    groups, v = rebuild(folder, width)
    anchor, quarter = (int(q[0]) for q in np.where(groups == anchor_id - 1))
    from scipy.optimize import LinearConstraint, milp
    from scipy.sparse import csr_matrix

    p = np.asarray(json.loads((folder / "flights.json").read_text()))
    cs, aa = calc(v, p, stride)
    col = np.arange(55) % 11
    rms = [
        np.sqrt(x[np.arange(55), linear_sum_assignment(x[:, col])[1] % 11].mean())
        for x in cs
    ]
    i = int(np.argmin(rms))
    c, a = cs[i], aa[i]
    print("Top flight residuals", np.sort(rms)[:3])
    step = np.array([27, 85, 27, 27, 27, 33, 35, 36, 40, 43])
    width = np.array([6, 10, 6, 6, 6, 6, 6, 6, 6, 6])
    choices = [np.flatnonzero(np.isfinite(c[:, k])) for k in range(11)]
    paths = []

    def add(seq):
        k = len(seq)
        if k == 11:
            paths.append(seq)
            return
        for j in choices[k]:
            if j in seq:
                continue
            if (
                k
                and abs(diff(a[j, k] - a[seq[-1], k - 1] - step[k - 1])) > width[k - 1]
            ):
                continue
            if k in range(1, 6) and np.nanmax(abs(v[j])) != np.nanmax(abs(v[seq[0]])):
                continue
            add(seq + [j])

    add([])
    paths = np.asarray(paths)
    # At steep elevations the beam leaves the echo layer. Test the
    # steady decline in usable coverage along each candidate high-angle scan.
    gate = np.isfinite(v).sum((1, 2))
    P = paths[np.all(np.diff(gate[paths[:, 7:]], axis=1) < 0, axis=1)]
    print("Admissible paths before and after coverage check", len(paths), len(P))
    phi = a[P, np.arange(11)]
    delta = diff(np.diff(phi, axis=1) - step)
    loss = np.sum((delta / (width / 2)) ** 2, axis=1)
    # The lower six angles share one speed code. Include the shape
    # residual in that ambiguous band in 4 m/s units (robust-fit scale).
    loss += np.sum(c[P[:, :6], np.arange(6)], axis=1) / 16
    M = csr_matrix(
        (np.ones(P.size), (P.ravel(), np.arange(P.size) // 11)), shape=(55, len(P))
    )

    # Keep both the antenna progression and the time order. A valid
    # cover can use each whole scan once. Relative phases are modulo
    # one quarter turn until resolved from the surviving reference.
    def unwrap(keep):
        phase0 = (a[anchor, 6] + 90 * quarter) % 360
        relative = (phi[keep, 6] - phase0 + 1e-6) % 90
        order = np.argsort(relative)
        seq = P[keep][order]
        phase = phi[keep][order]
        starts = np.empty(seq.shape)
        starts[:, 6] = phase0 + relative[order]
        for j in range(6, 10):
            starts[:, j + 1] = (
                starts[:, j] + step[j] + diff(phase[:, j + 1] - phase[:, j] - step[j])
            )
        for j in range(5, -1, -1):
            starts[:, j] = (
                starts[:, j + 1]
                - step[j]
                - diff(phase[:, j + 1] - phase[:, j] - step[j])
            )
        return seq, phase, starts

    rejected = []
    valid = []
    constraints = [LinearConstraint(M, 1, 1)]
    for _ in range(40):
        trial = milp(
            loss, integrality=1, constraints=constraints, options={"mip_rel_gap": 0.0}
        )
        if trial.status == 2:
            break
        if not trial.success:
            raise RuntimeError("No certified optimum")
        keep = trial.x > 0.5
        seq, phase, starts = unwrap(keep)
        increments = np.diff(starts, axis=0)
        # Reject entire path pairs if their relative order violates the
        # admission window. Their timestamps are tied to the reference tilt.
        bad = np.flatnonzero(((increments <= 0) | (increments >= 50)).any(axis=1))
        if not len(bad):
            valid.append((trial.fun, seq, phase, starts))
            if len(valid) == 2:
                break
            constraints.append(LinearConstraint(keep.astype(float), 0, 4))
        else:
            idx = np.flatnonzero(keep)
            origin = (a[anchor, 6] + 90 * quarter) % 360
            idx = idx[np.argsort((phi[keep, 6] - origin + 1e-6) % 90)]
            for t in bad:
                row = np.zeros(len(P))
                row[idx[t : t + 2]] = 1
                constraints.append(LinearConstraint(row, 0, 1))
            rejected.append(trial.fun)
    else:
        raise RuntimeError("Enumeration inconclusive")
    assert valid
    print(
        "First two time-consistent cover costs",
        [z[0] for z in valid],
        "rejected",
        len(rejected),
    )
    if len(valid) > 1:
        assert valid[1][0] - valid[0][0] > 1e-6
    _, seq, phase, starts = valid[0]
    print(
        "Between-volume advance",
        np.diff(starts, axis=0).min(),
        np.diff(starts, axis=0).max(),
    )
    shift = np.rint((starts - phase) / 90).astype(int)
    table = np.take_along_axis(
        groups[seq], (shift[:, :, None] + np.arange(4)) % 4, axis=2
    )
    return dict(flight=i + 1, volumes=(table + 1).tolist())


if __name__ == "__main__":
    import warnings

    warnings.filterwarnings("ignore", message="Mean of empty slice")
    folder = Path(sys.argv[1])
    (folder / "answer.json").write_text(json.dumps(reconstruct(folder)) + "\n")
