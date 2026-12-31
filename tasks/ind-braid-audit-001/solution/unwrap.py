"""Lift a measured doubled phase to a spatially coherent complex field."""

import cv2
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import breadth_first_order, minimum_spanning_tree


def sync(z, regularize=False, circular=False):
    # z contains just one of two square roots per pixel. For two neighbors
    # the sign of their dot product minimizes their squared difference.
    # The absolute dot product is a confidence score, low near phase vortices.
    ids = np.arange(z.size, dtype=np.int32).reshape(z.shape)
    v = np.r_[ids[1:].ravel(), ids[:, 1:].ravel()]
    u = np.r_[ids[:-1].ravel(), ids[:, :-1].ravel()]
    if circular:
        v = np.r_[np.roll(ids, -1, axis=0).ravel(), np.roll(ids, -1, axis=1).ravel()]
        u = np.r_[ids.ravel(), ids.ravel()]
    flat = z.ravel()
    confidence = abs((flat[v] * flat[u].conj()).real)
    if regularize:
        # A single high-contrast edge can otherwise join two extensive
        # domains with opposite signs. Prefer low residual gradients.
        residual = abs(flat[v]) ** 2 + abs(flat[u]) ** 2 - 2 * confidence
        confidence /= np.maximum((10.0 if circular else 200.0) + residual, 1.0)
    # Negate the scores and keep zero-confidence links at field stops.
    graph = coo_matrix((-confidence - 1, (v, u)), shape=(z.size, z.size))
    tree = minimum_spanning_tree(graph)
    _, pred = breadth_first_order(tree, 0, directed=False)
    pred[0] = 0
    # Accumulate the signs along the highest-confidence spanning tree.
    # Pointer jumping folds parent and grandparent into one step per round.
    signs = np.where((flat * flat[pred].conj()).real >= 0, 1, -1).astype(np.int8)
    for _ in range(int(np.ceil(np.log2(z.size)))):
        signs *= signs[pred]
        pred = pred[pred]
    x = np.ascontiguousarray(z * signs.reshape(z.shape))
    # A local Gaussian vote repairs isolated slips. The remaining common
    # sign can be absorbed in the unknown transfer of the phase mask.
    for _ in range(4):
        g = cv2.GaussianBlur(x.view(np.float32).reshape(*x.shape, 2), (5, 5), 0.84)
        y = g.view(np.complex64).reshape(x.shape) - 0.23 * x
        x[(x * y.conj()).real < 0] *= -1
    return x


def smooth_sync(z):
    """Use an averaged second harmonic only to choose the branch of raw roots."""
    doubled = z**2 / np.maximum(abs(z), 0.0001)
    g = cv2.GaussianBlur(doubled.view(np.float32).reshape(*z.shape, 2), (5, 5), 0.55)
    ph = g.view(np.complex64).reshape(z.shape)
    x = sync(np.sqrt(ph * abs(ph)))
    out = np.where((x * z.conj()).real >= 0, z, -z)
    for _ in range(4):
        g = cv2.GaussianBlur(out.view(np.float32).reshape(*z.shape, 2), (5, 5), 0.84)
        y = g.view(np.complex64).reshape(z.shape) - 0.23 * out
        out[(out * y.conj()).real < 0] *= -1
    return out
