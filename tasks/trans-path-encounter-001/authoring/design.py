"""Choose unambiguous time windows from UCI 536 real-world track data."""

import itertools

import numpy as np
from ground import intervals, read

N = 41
PERMS = np.array(list(itertools.permutations(range(4))))


def evaluate(pos):
    p = pos[:, 0]
    d = np.linalg.norm(p[:, None, None, :] - pos[None, :, 1:, :], axis=-1)
    path = d.min((0, 1))
    sync = d[np.arange(N), np.arange(N)].min(0)
    follow = np.sqrt((d[np.arange(N - 10), np.arange(10, N)] ** 2).mean(0))
    ia = path.argmin()
    dist = d[:, :, ia]
    i, j = np.unravel_index(dist.argmin(), dist.shape)
    gap = [np.diff(np.sort(m))[0] for m in (path, sync, follow)]
    alt = dist[np.triu_indices(N)] if i > j else dist[np.tril_indices(N)]
    gap.append(alt.min() - dist[i, j])
    return (
        list(
            map(
                int,
                [
                    ia + 1,
                    sync.argmin() + 1,
                    ia + 1 if i > j else 0,
                    follow.argmin() + 1,
                ],
            )
        ),
        np.array(gap),
        [i, j],
    )


def association(u):
    target = u[:-1].copy()
    target[1:] += np.diff(u[:-1], axis=0)
    d = np.linalg.norm(target[:, None] - u[1:, PERMS, :], axis=3)
    costs = np.linalg.norm(d, axis=-1)
    return (costs[:, 1:].min(1) - costs[:, 0]).min()


def search():
    opts = []
    for key, t, p, R in intervals(read(), N):
        for ids in itertools.combinations(R, 3):
            u = np.stack([p] + [R[a][0] for a in ids], axis=1)
            q = u.reshape(-1, 2)
            mid = (q.min(0) + q.max(0)) / 2
            scale = 850 / np.ptp(q, axis=0).max()
            v = (u - mid) * [scale, -scale]
            dist = min(
                np.linalg.norm(v[:, i] - v[:, j], axis=1).min()
                for i, j in itertools.combinations(range(4), 2)
            )
            if dist < 13:
                continue
            labels, margins, ij = evaluate(v)
            if min(margins) < 5 or abs(ij[0] - ij[1]) < 5:
                continue
            a = association(v)
            if a < 15:
                continue
            score = (
                labels[0] != labels[1],
                len(set(labels[:2] + labels[3:])),
                min(min(margins), 20),
                -dist,
            )
            opts.append((score, (key, t, ids, labels, margins, ij, a, dist), v, u))
    return sorted(opts, key=lambda r: r[0], reverse=True)


if __name__ == "__main__":
    o = search()
    print(len(o))
    seen = set()
    for _, (key, t, ids, l, m, ij, a, d), v, u in o:
        if key in seen:
            continue
        seen.add(key)
        print(key, t, ids, l, np.round(m, 1), ij, round(a, 1), round(d, 1))
