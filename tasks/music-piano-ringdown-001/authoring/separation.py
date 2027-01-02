"""Conditional alternatives for the phase-averaged images."""

import numpy as np
from itertools import combinations


def gap(D, spatial, L, H, ids, maps, shutters, d):
    # Any rival fitting at least as well in raw L2 is at most twice
    # the observed residual from this prediction, by the triangle inequality.
    y = maps.ravel().astype(float)
    matrix = d.transport(shutters, spatial)
    gram = matrix.T @ matrix
    ev = np.linalg.eigvalsh(gram)
    sigma = np.sqrt(ev[0])
    assert sigma > 0
    drives = D[:, ids].reshape(144, 12, 2).sum(2).T
    field = H @ drives
    power = abs(field) ** 2 * (L / 1.0e8)
    counts = d.integrate(field, spatial, L, shutters)
    radius = 2 * np.linalg.norm(counts - y) / d.COUNTS / sigma
    # For fixed drives also cover every possible alternative row of
    # switches, quotienting out reversal of the entire row.
    A = 1.0 - 2.0 * (np.arange(2048)[:, None] >> np.arange(11, -1, -1) & 1)
    alt = abs(A @ drives) ** 2 * (L / 1.0e8)
    switch = []
    for mask, p in zip(H, power, strict=True):
        other = (A != mask * mask[0]).any(1)
        assert other.sum() == 2047
        switch.append(float(np.linalg.norm(alt[other] - p, axis=1).min() / radius))
    assert min(switch) > 1
    single = []
    for k in range(12):
        other = np.delete(ids, np.s_[2 * k : 2 * k + 2])
        pool = np.setdiff1d(np.arange(32), other // 16 % 32)
        a, b = np.triu_indices(len(pool), 1)
        u = (
            np.repeat(pool[a], 256) * 16
            + np.tile(np.arange(16).repeat(16), len(a))
            + 512 * k
        )
        v = np.repeat(pool[b], 256) * 16 + np.tile(np.arange(16), 16 * len(a)) + 512 * k
        keep = (u != ids[2 * k]) | (v != ids[2 * k + 1])
        assert keep.sum() == 11519
        # Subtracting the mean across repeats cancels the entire
        # self term. Only interference with other drivers remains.
        diff = D[:, u[keep]] + D[:, v[keep]] - drives[k, :, None]
        z = H[:, k, None] * field
        z -= z.mean(0)
        # Exact squared norm of the centered differences, avoiding
        # a 16 x 144 x 11519 tensor for every site.
        a = diff.real
        b = diff.imag
        weights = (2 * L / 1.0e8) ** 2
        ss = (
            (weights * (z.real**2).sum(0)) @ (a * a)
            + (weights * (z.imag**2).sum(0)) @ (b * b)
            + 2 * (weights * (z.imag * z.real).sum(0)) @ (a * b)
        )
        single.append(np.sqrt(ss.min()))
    ratios = []
    for i, j in combinations(range(24), 2):
        if i // 2 == j // 2:
            continue
        x = ids[i]
        w = ids[j]
        alt = (
            field
            + H[:, i // 2, None] * (D[:, x // 512 * 512 + w % 512] - D[:, x])
            + H[:, j // 2, None] * (D[:, w // 512 * 512 + x % 512] - D[:, w])
        )
        ratios.append(np.linalg.norm(abs(alt) ** 2 * L / 1.0e8 - power) / radius)
    shift = counts * np.exp(0.012)
    global_ratio = np.linalg.norm(power) * (-np.expm1(-0.012)) / radius
    return dict(
        switch_ratio=min(switch),
        smallest_singular_value=float(sigma),
        condition=float(np.sqrt(ev[-1]) / sigma),
        single_ratio=float(min(single) / radius),
        swap_ratio=float(min(ratios)),
        shifted_max_delta=int(abs(np.rint(shift) - y).max()),
        shifted_changed=int((np.rint(shift) != y).sum()),
        global_tick_ratio=float(global_ratio),
        max_error=float(abs(counts - y).max()),
        pixels=y.size,
        modal_radius=float(radius),
    )
