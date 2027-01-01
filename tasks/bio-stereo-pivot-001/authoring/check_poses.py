"""Check a reported blind reconstruction using the withheld measurements."""

from recompute import np, Rot, r, H, B, keep, x, a
from pathlib import Path
from itertools import product


def estimate(b, p, t):
    A = np.concatenate([H[keep], -b[keep]], axis=2).reshape(-1, 6)
    v = (p - t)[keep].ravel()
    h = np.linalg.lstsq(A, v, rcond=None)[0]
    return h[:3], np.sqrt(np.mean((A @ h - v) ** 2))


def err(v):
    return np.linalg.norm(v - x[:3])


def compare(base):
    b, p, t = base
    bt, pt, tt = B, r[:, 6:9], r[:, 13:16]
    for i, j, k in product([0, 1], repeat=3):
        h, rms = estimate([b, bt][i], [p, pt][j], [t, tt][k])
        print(
            "measured back rotation / back position / head",
            i,
            j,
            k,
            h.round(3),
            "error",
            round(err(h), 3),
            "rms",
            round(rms, 3),
        )
    true = estimate(bt, pt, tt)[0]
    for i in range(0, 120, 10):
        s = slice(i, i + 10)
        u, v, w = bt.copy(), pt.copy(), tt.copy()
        u[s], v[s], w[s] = b[s], p[s], t[s]
        d = estimate(u, v, w)[0] - true
        print(
            i,
            "position mean body,head",
            np.mean(p[s] - pt[s], 0).round(2),
            np.mean(t[s] - tt[s], 0).round(2),
            "effect",
            d.round(2),
            round(np.linalg.norm(d), 3),
        )


if __name__ == "__main__":
    raw = np.loadtxt("authoring/pose_a.csv", delimiter=",")
    base = [raw[:, :9].reshape(-1, 3, 3), raw[:, 9:12], raw[:, 12:]]
    assert np.allclose(
        estimate(*base)[0], [-21.006, -30.348, 0.708], rtol=0, atol=0.0005
    )
    compare(base)

    import runpy

    reference = runpy.run_path("authoring/control_setup.py")
    X, Z, interp = [reference[k] for k in ("X", "Z", "B")]
    print("Worked reference")
    compare([interp, X, Z])
    for k in range(70, 121, 10):
        alt = [np.concatenate([u[:k], v[k:]]) for u, v in zip(base, [interp, X, Z])]
        bh = [base[0], alt[1], base[2]]
        print(
            "use worked positions from frame",
            k,
            "back only error",
            round(err(estimate(*bh)[0]), 3),
            "all error",
            round(err(estimate(*alt)[0]), 3),
        )
    pt = r[:, 6:9]
    for j in (0, 90, 100, 110):
        for label, P in [("A", base[1]), ("worked", X)]:
            print(
                "back position from",
                j,
                label,
                "median",
                round(np.median(np.linalg.norm((P - pt)[j:], axis=1)), 3),
            )
