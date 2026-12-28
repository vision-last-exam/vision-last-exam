"""Offline quantitative diagnostics and ablations. Only authoring reads GT."""

import hashlib
import json
import sys
from itertools import combinations_with_replacement, product
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "solution"), str(ROOT / "tests")]
from solve import CAL, QUERIES, contrasts, encode, lift, load, orient, project, register, unit, unmix
from evaluate import within

MEDIA = ROOT / "environment" / "assets"
TRUTH = json.loads((ROOT / "tests" / "gt.json").read_text())
GT = unit(np.array([TRUTH[k] for k in QUERIES]))


def audit():
    digest = hashlib.sha256()
    files = sorted(MEDIA.iterdir())
    assert [f.stem for f in files] == ["c1", "c2", "c3"] + QUERIES
    for file in files:
        data = file.read_bytes()
        pos = 8
        while pos < len(data):
            assert data[pos+4:pos+8] in (b"IHDR", b"IDAT", b"IEND")
            pos += int.from_bytes(data[pos:pos+4], "big") + 12
        assert pos == len(data)
        with Image.open(file) as image:
            assert image.size == (288, 256) and not image.info
            digest.update(np.asarray(image, dtype="<u2").tobytes())
    assert digest.hexdigest() == "cbb7cc1875ff28a2c60070cdfe8b1616284282e3d0c31880d3dad19365fa14da"
    print("PNG count/bytes:", len(files), sum(f.stat().st_size for f in files))


def angles(rows, truth=GT):
    dots = (unit(rows) * truth).sum(axis=1)
    return np.degrees(np.arccos(np.clip(abs(dots), 0, 1)))


def evaluate(label, rows):
    answer = encode(rows)
    n = sum(within(answer[k], TRUTH[k]) for k in QUERIES)
    error = angles(np.array(list(answer.values())))
    stats = np.percentile(error, [50, 95, 100])
    print(f"{label}: {n}/61, reward {int(n == 61)}, median/p95/max {stats.round(4)} deg")
    return error


def baseline(x):
    # Single-probe methods get the same registered features as the joint fit.
    coef = unit(x.T)[3:] @ unit(x.T)[:3].T
    evaluate("nearest calibration by cosine", CAL[coef.argmax(axis=1)])
    pred = np.linalg.lstsq(x[:, :3], x[:, 3:], rcond=None)[0].T
    evaluate("three-probe linear projector regression", project(pred @ lift(CAL)))
    # Approximate squared probe correlations from inner products of whitened
    # scores. Try all signs; select by consistency with unit length.
    w = np.linalg.eigh(x.T @ x)[1][:, -5:] * np.sqrt(2 * x.shape[1] / 15)
    mags = np.sqrt(np.clip(w[3:] @ w[:3].T + 1/3, 0, 1))
    signs = np.array([[1, a, b] for a, b in product([1, -1], repeat=2)])
    candidates = (mags[:, None, :] * signs) @ np.linalg.inv(CAL.T)
    choice = abs(np.linalg.norm(candidates, axis=2) - 1).argmin(axis=1)
    evaluate("whitened three-probe phase retrieval", unit(candidates[np.arange(61), choice]))


def main():
    audit()
    all_axes = np.vstack([CAL, GT])
    pair = np.degrees(np.arccos(np.clip(abs(all_axes @ all_axes.T), 0, 1)))
    np.fill_diagonal(pair, np.inf)
    print("min axis separation, abs(det calibration):", pair.min(), abs(np.linalg.det(CAL)))
    print("calibration Gram:", (CAL @ CAL.T).round(5))
    quartics = np.column_stack([np.prod(all_axes[:, cols], axis=1)
                               for cols in combinations_with_replacement(range(3), 4)])
    print("quartic rank/condition:", np.linalg.matrix_rank(quartics), np.linalg.cond(quartics))
    i = np.arange(61)
    az, z = i * np.pi * (3 - np.sqrt(5)), (i + .5) / 61
    r = np.sqrt(1 - z*z)
    evaluate("text-only uniform hemisphere", np.column_stack((r*np.cos(az), r*np.sin(az), z)))
    evaluate("privileged: true set in lexicographic order", GT[np.argsort(GT[:, 0])])

    data = load(MEDIA)
    print("raw range:", data.min(), data.max())
    raw = np.log(data.reshape(-1, 64).clip(100))
    raw -= raw.mean(0)
    raw -= raw.mean(1, keepdims=True)
    evaluate("raw log PCA + joint fit", orient(unmix(raw)[0])[0][1][3:])
    evaluate("smoothed interior without registration", orient(unmix(contrasts(data))[0])[0][1][3:])
    x = contrasts(register(data))
    baseline(x)
    g, eig, scores = unmix(x)
    print("eig5/eig6:", eig[-5] / eig[-6])
    print("whitened residuals:", scores.round(5))
    fits = orient(g)
    print("sign-fit norms:", np.array([s for s, _ in fits]).round(5))
    rows = fits[0][1][3:]
    err = evaluate("joint fit", rows)
    assert err.max() < np.degrees(np.arctan(.1))
    print("max error at:", QUERIES[err.argmax()])
    evaluate("runner-up sign fit", fits[1][1][3:])
    evaluate("cyclic query reassignment", np.roll(rows, 1, axis=0))
    # Break anatomical correspondence while preserving each column histogram.
    rng = np.random.default_rng(144)
    shuffled = rng.permuted(x, axis=0)
    shuffled -= shuffled.mean(1, keepdims=True)
    evaluate("independent voxel shuffle", orient(unmix(shuffled)[0])[0][1][3:])
    for test in range(3):
        order = np.r_[0:3, rng.permutation(61) + 3]
        recovered = orient(unmix(x[:, order])[0])[0][1]
        evaluate(f"query reorder + undo {test}", recovered[np.argsort(order)][3:])
    for block in range(5):
        keep = (np.arange(len(x)) % 20) // 4 != block
        sub = x[keep]
        sub = sub - sub.mean(axis=0)
        evaluate(f"omit interior slab {block}", orient(unmix(sub)[0])[0][1][3:])

    # Observer proxy: compare nearest-pair changes in fitted log signal with
    # residuals of the same two acquisitions. This uses GT only for analysis.
    q = lift(all_axes)
    q -= q.mean(0)
    model = x @ q @ np.linalg.pinv(q)
    a, b = np.unravel_index(pair.argmin(), pair.shape)
    delta = model[:, a] - model[:, b]
    resid = x[:, a] - x[:, b] - delta
    print("closest pair: median abs modeled log change / residual difference",
          np.median(abs(delta)), np.median(abs(resid)))


if __name__ == "__main__":
    main()
