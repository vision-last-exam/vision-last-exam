"""Probe frequency sensitivity and independent circular re-reads without refitting."""

import sys
import json
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "solution"))
from recover import match, media, unwrap


def report(truth, score):
    ranked = score.transpose(0, 2, 1, 3).reshape(147, -1)
    got = ranked.argmax(axis=1)
    correct = got == truth
    return (
        int(correct.sum()),
        int(correct.reshape(21, 7).all(axis=1).sum()),
        float(np.min(np.diff(np.sort(ranked, axis=1)[:, -2:]))),
    )


def main():
    path = root / "environment/assets"
    a = media(path, "A", "audio")
    b = media(path, "B", "audio").reshape(-1, 3840)
    a = np.concatenate([a[:, :-1], a[:, 1:]], axis=-1).reshape(-1, 3840)
    chain = json.loads((root / "tests/gt.json").read_text())["chain"]
    wanted = np.empty((21, 7), int)
    for (_, j, _, s), q in zip(chain, chain[1:]):
        wanted[j - 1] = 20 * (q[0] - 1) + np.array(s)
    n, u = unwrap(a, b)
    for l in (0, 12, 18, 19, 20, 21, 22, 24):
        print(
            "first bin",
            l,
            "hits, sets, min top gap",
            report(wanted.ravel(), match(a, u, n, l / n)),
        )
    rng = np.random.default_rng(91)
    for k in range(3):
        # Further change every read head and the order of the query blocks.
        indices = rng.permutation(len(b))
        reread = np.array([np.roll(x, int(rng.integers(len(x)))) for x in b[indices]])
        n, v = unwrap(a, reread)
        print("rotated", k, report(wanted.ravel()[indices], match(a, v, n)))


if __name__ == "__main__":
    main()
