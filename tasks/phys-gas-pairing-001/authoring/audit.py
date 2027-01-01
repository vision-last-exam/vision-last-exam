"""Diagnostics over the fixed population. No individual case is removed."""

from pathlib import Path
import json, sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "solution"))
from infer import parts, observations, score, assignment, spectral_weights, np

root = Path(sys.argv[1])
target = root.parent / "gt.json"
if not target.is_file():
    target = root.parents[1] / "tests/gt.json"
gt = np.array(json.loads(target.read_text())["partners"])
rows = np.arange(len(gt))


def report(name, M):
    a, value = assignment(M)
    mismatches = [(int(i + 1), int(a[i]), int(gt[i])) for i in rows if a[i] != gt[i]]
    print(
        name,
        "assigned",
        len(gt) - len(mismatches),
        "top1",
        int(np.sum(1 + np.argmax(M, axis=1) == gt)),
        "score",
        round(value, 6),
        "miss",
        mismatches,
        flush=True,
    )


def numbers(name, v, w):
    M = -abs(
        (v - v.mean())[:, None] / (v.std() + 1e-9)
        - (w - w.mean())[None, :] / (w.std() + 1e-9)
    )
    report(name, M)


def inspect(obs):
    C, pv, spectra = obs
    for i in range(2):
        area = np.array([v[i].sum() for v in C])
        parea = np.array([v[i].sum() for v in pv])
        numbers("total_" + str(i), area, parea)
    numbers(
        "width", np.array([np.sum(q[0].any((1, 2))) for q in C]), (spectra > 0).sum(1)
    )
    numbers(
        "size",
        np.array([f.stat().st_size for f in sorted(root.glob("C*.webp"))]),
        np.array([f.stat().st_size for f in sorted(root.glob("P*.png"))]),
    )
    S, T = parts(obs)
    A = score(S, T)
    report("primary", A)
    chosen, val = assignment(A)
    alt = []
    for i, j in enumerate(chosen):
        W = A.copy()
        W[i, j - 1] = -1e6
        other, v = assignment(W)
        alt.append((val - v, i, v, other))
    gap, i, v, other = min(alt, key=lambda x: x[0])
    print(
        "best different",
        v,
        "gap",
        gap,
        [
            (int(r + 1), int(chosen[r]), int(other[r]))
            for r in rows
            if chosen[r] != other[r]
        ],
        flush=True,
    )
    report("raw_flux", S[1])
    report("area_by_channel", S[0])
    report("profiles", S.mean(0))
    report("slits", T.mean(0))
    report("major_only", T[0])
    report("narrow", score(S, T[::2]))
    report("free", score(S, T[1::2]))
    for alpha in [0.1, 0.2, 0.25, 1 / 3, 0.4, 0.6, 2 / 3, 1.0]:
        report("slit_weight_" + str(round(alpha, 4)), score(S, T, alpha))
    for width in (0.42, 0.58):
        sm = np.array(
            [
                spectral_weights(
                    np.array([q[j].sum(axis=(1, 2)) for q in C]), spectra, width
                )
                for j in (0, 1)
            ]
        )
        report("smoothing_" + str(width), score(sm, T))
    for t in (32, 42):
        report("saturation_" + str(t), score(*parts(observations(root, t))))


if __name__ == "__main__":
    inspect(observations(root))
