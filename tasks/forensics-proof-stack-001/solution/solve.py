"""Find repeated impression detail under directed parallax, from proofs alone."""

import json
import os
from itertools import combinations, permutations
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import sparse
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import linprog


def read(work):
    return np.stack([np.asarray(Image.open(work / f"P{i:02d}.png"), dtype=float)
                     for i in range(1, 21)])


def affinities(images, whiten=True):
    # Approximate additive optical densities, then isolate variations in
    # vertical stroke edges. Marginalize the common type across proofs.
    a = -np.log(np.maximum(images - 3, 5) / 248)
    a -= gaussian_filter1d(a, 1.0, axis=2)
    a -= a.mean(axis=0)
    n = len(a)
    if whiten:
        # Suppress common focus/weight/registration modes. Centering costs
        # one dimension. This is the polar factor, not a learned dictionary.
        u, _, vt = np.linalg.svd(a.reshape(n, -1), full_matrices=False)
        a = np.einsum("ij,jk->ik", u[:, :-1], vt[:-1]).reshape(a.shape)
    power = np.sum(a * a) / n
    # If a film moves right, later-slot detail is sampled farther right.
    return [np.einsum("ihw,jhw->ij", a[:, :, :-d], a[:, :, d:]) / power
            for d in (1, 2, 3)]


def incidence(indices, count):
    columns = np.repeat(np.arange(len(indices)), indices.shape[1])
    return sparse.csr_matrix((np.ones(indices.size), (indices.ravel(), columns)),
                             shape=(count, len(indices)))


class Histories:
    def __init__(self, n):
        self.n = n
        self.rows = np.array(list(permutations(range(n), 4)))
        self.slots = incidence(self.rows + n * np.arange(4), 4 * n)
        codes = [n * np.minimum(a, b) + np.maximum(a, b)
                 for a, b in combinations(self.rows.T, 2)]
        self.pairs = incidence(np.column_stack(codes), n * n)

    def weights(self, scores):
        r = self.rows
        return sum(scores[j-i-1][r[:, i], r[:, j]] for i, j in combinations(range(4), 2))

    def maximize(self, weights, *, exclusive=True, exclude=None):
        """Return LP masses and an upper bound checked against every column."""
        cap = self.pairs if exclusive else self.pairs[:0]
        limit = np.ones(cap.shape[0])
        if exclude is not None:
            # Any different integral cover changes at least two histories.
            cap = sparse.vstack([cap, sparse.csr_matrix(exclude[None, :])])
            limit = np.r_[limit, self.n - 2]

        # Start with the strongest candidates per A proof. Dual pricing
        # below reopens every omitted history, including weak local fits.
        groups = weights.reshape(self.n, -1)
        offsets = np.arange(self.n)[:, None] * groups.shape[1]
        active = (np.argsort(-groups, axis=1)[:, :200] + offsets).ravel()
        while True:
            fit = linprog(-weights[active], A_ub=cap[:, active], b_ub=limit,
                          A_eq=self.slots[:, active], b_eq=np.ones(4 * self.n),
                          method="highs")
            if not fit.success:
                if fit.status == 2 and len(active) < len(weights):
                    active = np.arange(len(weights))
                    continue
                raise RuntimeError(fit.message)
            slot_price = -fit.eqlin.marginals
            pair_price = np.maximum(0, -fit.ineqlin.marginals)
            gain = weights - slot_price @ self.slots - pair_price @ cap
            if gain.max() < 1e-6:
                # Even a fractional cover has mass n, hence the correction.
                upper = slot_price.sum() + pair_price.dot(limit) + self.n * max(0, gain.max())
                mass = np.zeros(len(weights))
                mass[active] = fit.x
                return mass, upper
            add = np.argsort(-gain)[:200]
            updated = np.union1d(active, add[gain[add] > 1e-6])
            if len(updated) == len(active):
                raise RuntimeError("No progress pricing columns")
            active = updated

    def decode(self, images):
        mass, _ = self.maximize(self.weights(affinities(images)))
        if np.max(np.abs(mass - mass.round())) > 1e-5:
            raise ValueError("Ambiguous cover")
        return self.rows[mass > 0.5]


def answer(rows):
    return {f"P{row[0]+1:02d}": (row[1:] + 1).tolist() for row in rows}


if __name__ == "__main__":
    workspace = Path(os.environ.get("VLE_WORKSPACE_DIR", "/workspace"))
    proofs = read(workspace)
    result = Histories(len(proofs)).decode(proofs)
    (workspace / "answer.json").write_text(json.dumps(answer(result)) + "\n")
