"""Read-only diagnostics. The edit log is used to score, never to fit."""

import json
import sys
from pathlib import Path

import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from recover import attempt, decode, features, foreground, sounds, weights


def visual(truth, rows):
    n = par = ok = 0
    for i, j, u, _ in truth[:-1]:
        (_, p, h), _ = rows[j - 1]
        par += p == i
        n += sum(int(p == i and x == y) for x, y in zip(u, h))
        ok += int(p == i and u == h)
    return dict(
        correct_parents=par,
        exact_blocks=n,
        complete_sets=ok,
        minimum_gap=min(d - c for ((c, *_), (d, *_)) in rows),
    )


def check(truth, rows):
    a, v = 0, 0
    for i, j, u, _ in truth[:-1]:
        w = rows[j - 1, i - 1]
        a += sum(int(x == y) for x, y in zip(u, w))
        v += int(list(w) == u)
    return dict(blocks_given_parent=a, sets_given_parent=v)


def audit(truth, m, audio):
    A, B, a, b, votes, arm = m
    out = {}
    r = out["geometry"] = {"votes": len(votes), "lever": float(arm)}
    for width in (4, 6, 10, 20):
        grid = np.arange(257)
        r[str(width)] = int(
            grid[np.exp(-0.5 * ((grid[:, None] - votes) / width) ** 2).sum(1).argmax()]
        )
    gap = r["6"]
    f = foreground(a, b, gap / 2)
    for label, l in [("raw", 0.0), ("roll", arm)]:
        D = weights(A, B, l)[0]
        out["local_" + label] = check(truth, D.argmin(axis=3))
    out["pairwise"] = visual(truth, attempt(A, B, arm))
    for h in (72, 80, arm, 90, 96):
        out["fused_" + str(h)] = visual(truth, attempt(A, B, h, 1.5 * (1 - f**2)))
    sweep = []
    for w in (4, 6, 10, 20):
        for gain in (1.25, 1.5, 1.75):
            chain = decode(m, audio, gain, w)
            sweep.append(dict(width=w, weight=gain, exact=chain == truth))
    out["sweep"] = sweep
    sound = audio.transpose(0, 2, 1, 3).reshape(21, 7, -1)
    ranked = np.sort(sound, axis=-1)
    out["sound_min_gap"] = float((ranked[:, :, -1] - ranked[:, :, -2]).min())
    out["cases"] = []
    for j, ((c, i, x), (d, k, y)) in enumerate(attempt(A, B, arm, 1.5 * (1 - f**2))):
        out["cases"].append(
            dict(
                B=j + 1,
                picture_margin=round(float(d - c), 6),
                runner_up_changes_parent=i != k,
                displaced_blocks=sum(p != q for p, q in zip(x, y)),
                min_audio_margin=round(
                    float(np.min(ranked[j, :, -1] - ranked[j, :, -2])), 6
                ),
            )
        )
    return out


if __name__ == "__main__":
    p = root / "environment/assets"
    gt = json.loads((root / "tests/gt.json").read_text())["chain"]
    result = audit(gt, features(p), sounds(p))
    print(json.dumps(result, indent=2))
