"""Recover the U/R/F stickers after every turn by moving backward from solved."""

from functools import lru_cache

import numpy as np

X, Y, Z = np.eye(3, dtype=int)
NORMAL = np.array([Y, X, Z, -Y, -X, -Z])
RIGHT = np.array([X, -Z, X, X, Z, -X])
DOWN = np.array([Z, -Y, -Y, -Z, -Y, -Y])
POINTS = np.array(
    [
        n + r * v + c * h
        for n, h, v in zip(NORMAL, RIGHT, DOWN, strict=True)
        for r in (-1, 0, 1)
        for c in (-1, 0, 1)
    ]
)
AXES = NORMAL.repeat(9, 0)
SLOT = {(*p, *d): i for i, (p, d) in enumerate(zip(POINTS, AXES, strict=True))}


@lru_cache(None)
def permutation(move):
    # A forward movement takes sticker i to target[i]. Indexing an after-state
    # by that array restores the before-state.
    n = NORMAL["URFDLB".index(move[0])]
    chosen = POINTS @ n == 1
    sign = -1 if move.endswith("'") else 1

    def rotate(a):
        b = a.copy()
        b[chosen] = (b[chosen] @ n)[:, None] * n + sign * np.cross(b[chosen], n)
        return b

    target = np.array(
        [SLOT[(*p, *d)] for p, d in zip(rotate(POINTS), rotate(AXES), strict=True)]
    )
    assert len(set(target)) == 54
    return target


def colors(moves):
    urf = np.where((POINTS == [1, 1, 1]).all(1))[0]
    stickers = np.repeat(np.arange(1, 7), 9)
    out = [stickers[urf]]
    for move in reversed(moves):
        stickers = stickers[permutation(move)]
        out.append(stickers[urf])
    return np.stack(out[::-1])
