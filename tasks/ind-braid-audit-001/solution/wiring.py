"""Synchronize the phase taps of neighboring readout modules."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order, minimum_spanning_tree

MODULE = 12
# g=(rotation modulo 3, reflection flag), acting on the heterodyne phasor.
elements = np.arange(6)
rot = np.exp((-2j * np.pi / 3) * elements[:3])
parity = 1 - 2 * (elements // 3)
rgb = ((elements[None, :3] - elements[:, None]) * parity[:, None]) % 3
product = (elements[:, None] + parity[:, None] * elements) % 3 + 3 * (
    (elements[:, None] // 3) ^ (elements // 3)
)
inverse = (product == 0).argmax(1)


def recover(bgr, d=MODULE, extrap=-0.15, iters=6):
    h, w = bgr.shape[:2]
    ny, nx = h // (2 * d), w // (2 * d)
    ids = np.arange(ny * nx).reshape(ny, nx)
    b, g, r = np.moveaxis(bgr.astype(np.float32), -1, 0)
    z = 2 * r - g - b + 1j * np.float32(np.sqrt(3)) * (g - b)
    z[b + g + r < 120] = 0
    tiles = z.reshape(2, ny, d, 2, nx, d).transpose(1, 4, 2, 5, 0, 3)
    u = np.r_[ids[:-1].ravel(), ids[:, :-1].ravel()]
    v = np.r_[ids[1:].ravel(), ids[:, 1:].ravel()]

    def edge(offset):
        a = np.concatenate(
            [
                tiles[:-1, :, -1 - offset].reshape(-1, d * 4),
                tiles[:, :-1, :, -1 - offset].reshape(-1, d * 4),
            ]
        )
        b = np.concatenate(
            [
                tiles[1:, :, offset].reshape(-1, d * 4),
                tiles[:, 1:, :, offset].reshape(-1, d * 4),
            ]
        )
        return a, b

    a, b = edge(0)
    if extrap:
        a1, b1 = edge(1)
        a += extrap * (a - a1)
        b += extrap * (b - b1)
    products = np.stack([(a * b.conj()).sum(1), (a * b).sum(1)], 1)
    scores = (products[:, :, None] * rot).real.reshape(-1, 6)
    best = scores.argmax(axis=1)
    c = np.sort(scores, axis=1)
    conf = c[:, -1] - c[:, -2]

    # The outer ring has a known common orientation.
    ring = np.zeros_like(ids, dtype=bool)
    ring[[0, -1], :] = ring[:, [0, -1]] = True
    ring = ring.ravel()
    anchored = ring[u] & ring[v]
    conf[anchored] = conf.max() + 2
    best[anchored] = 0
    tree = minimum_spanning_tree(
        coo_matrix((-conf - 1, (u, v)), shape=(ids.size, ids.size))
    )
    seq, pred = breadth_first_order(tree, 0, directed=False)
    ii = seq[1:]
    jj = pred[ii]
    base = np.minimum(ii, jj)
    edge_id = np.where(abs(ii - jj) == 1, (ny - 1) * nx + base - base // nx, base)
    rel = best[edge_id]
    correction = np.zeros(ids.size, dtype=np.int32)
    correction[ii] = np.where(ii > jj, rel, inverse[rel])
    pred[0] = 0
    for _ in range(int(np.ceil(np.log2(ids.size)))):
        correction = product[correction[pred], correction]
        pred = pred[pred]

    # Improve each module by all four boundaries while fixing the collar.
    dest = np.concatenate((u, v))
    source = np.concatenate((v, u))
    costs = np.concatenate((scores, scores[:, inverse]))
    rr = np.arange(len(source))[:, None]
    free = ~ring
    for _ in range(iters):
        value = np.zeros((ids.size, 6))
        np.add.at(value, dest, costs[rr, product[inverse, correction[source, None]]])
        choice = value.argmax(axis=1)
        if np.all(choice[free] == correction[free]):
            break
        correction[free] = choice[free]
    return np.tile(rgb[correction].reshape(ny, nx, 3), (2, 2, 1))


def correct(bgr):
    h, w = bgr.shape[:2]
    d = MODULE
    taps = recover(bgr)
    tiles = bgr[:, :, ::-1].reshape(h // d, d, w // d, d, 3)
    out = np.take_along_axis(tiles, taps[:, None, :, None, :], axis=4)
    return np.ascontiguousarray(out.reshape(h, w, 3)[:, :, ::-1])
