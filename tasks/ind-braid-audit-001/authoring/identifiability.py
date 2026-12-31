"""Finite checks for uniqueness of station order and signs given exact mixed drives.

See README.md for the short proof of the period-four null-space property.
This audit is independent of the statistical argument for noisy photographs.
"""

import numpy as np
from generate import controls


def prove(drives, record):
    ring = np.array(record["ring"]) - 1
    signed = np.array(
        [[1 if b == "+" else -1 for b in row] for row in record["actuators"]]
    )
    s = np.asarray(drives, dtype=np.int64)[:, ring]
    c = signed[:, ring]
    assert s.shape == c.shape == (172, 32)
    offsets = [(h, h * h + d) for h in range(4) for d in range(-2, 3)]
    measured = s.copy()
    s = np.take_along_axis(
        s, (np.arange(32) - np.asarray(record["indexing"])[:, None]) % 32, axis=1
    )
    assert np.array_equal(s, sum(np.roll(c, o, (0, 1)) for o in offsets))

    # Adjacent stations share 16 of 20 terms. Every row must differ by <= 8.
    from offsets import exclude

    assert np.array_equal(exclude(measured), record["indexing"])
    assert exclude(measured[:, ::-1]) is None
    graph = abs(measured[:, :, None] - measured[:, None, :]).max(0) <= 8
    np.fill_diagonal(graph, False)
    forced = graph.sum(1) == 2
    edges = graph & (forced[:, None] | forced[None, :])
    known = np.eye(32, dtype=bool)
    assert np.array_equal(edges, np.roll(known, 1, 0) | np.roll(known, -1, 0))
    print(
        "possible neighbour pairs", graph.sum() // 2, "forced edges", edges.sum() // 2
    )

    # Any |x| <= 1 would obey <v,Ax> <= ||A^T v||_1. FFT is only used
    # to find a witness. The separating inequality is checked on integers.
    wrong = s[:, ::-1]
    kernel = np.zeros_like(s)
    for y, x in offsets:
        kernel[y, x] = 1
    power = abs(np.fft.fft2(kernel)) ** 2
    w = np.fft.ifft2(np.fft.fft2(wrong) / np.where(power > 1.0e-12, power, np.inf)).real
    v = np.rint(1000 * w).astype(np.int64)
    assert abs(v).max() < 10**9
    u = sum(np.roll(v, (-y, -x), (0, 1)) for y, x in offsets)
    lhs, rhs = (v * wrong).sum(), abs(u).sum()
    print("infeasible reflected cycle", lhs, ">", rhs)
    assert lhs > rhs

    # A difference between two solutions must repeat every four rows and
    # every four columns. Every residue class already uses both extremes.
    cells = c.reshape(43, 4, 8, 4)
    assert (cells.min(axis=(0, 2)) == -1).all() and (cells.max(axis=(0, 2)) == 1).all()
    print(
        "both signs in every residue class, minimum per sign",
        min((cells == a).sum((0, 2)).min() for a in (-1, 1)),
    )


if __name__ == "__main__":
    prove(*controls())
