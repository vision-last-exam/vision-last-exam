"""Find neighbors by ordered edge crossings, then analyze cuts in the river network."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

D = ((-1, 0), (0, 1), (1, 0), (0, -1))
TOL = 40


def read(path):
    coords, ports, nodes, links, heads = [], {}, {}, [], []
    for i, name in enumerate(sorted(path.glob("*.png"))):
        with Image.open(name) as img:
            assert img.getpalette()[:15] == [
                255,
                255,
                255,
                0,
                0,
                0,
                255,
                0,
                0,
                0,
                0,
                255,
                0,
                160,
                0,
            ]
            a = np.array(img)
        assert a.shape[0] == a.shape[1]
        m = a.shape[0] - 1
        y, x = np.nonzero(a)
        lookup = {}
        for r, c, v in zip(y.tolist(), x.tolist(), a[y, x].tolist()):
            p = len(coords)
            coords.append((i, r, c))
            lookup[r, c] = p
            for q in ((r - 1, c - 1), (r - 1, c), (r - 1, c + 1), (r, c - 1)):
                if q in lookup:
                    links.append((lookup[q], p))
            if v == 2:
                heads.append(p)
            elif v == 3:
                outlet = p
            elif v == 4:
                d, s = next(
                    (d, v)
                    for d, (u, v) in enumerate(
                        [(r, c), (m - c, r), (m - r, m - c), (c, m - r)]
                    )
                    if u == 0
                )
                nodes[i, d, s] = p
        for d in range(4):
            ports[i, d] = sorted(s for j, k, s in nodes if j == i and k == d)
    return i + 1, m, ports, nodes, links, len(coords), heads, outlet


def layouts(n, m, ports, tol=TOL):
    mates = defaultdict(list)
    for (i, d), u in ports.items():
        for (j, f), v in ports.items():
            if (
                j != i
                and len(v) == len(u)
                and u
                and all(abs(x + y - m) <= tol for x, y in zip(u, v[::-1]))
            ):
                mates[i, d].append((j, f))
    # Remove global translations and rotations by fixing a well-connected tile.
    first = max(range(n), key=lambda i: sum(map(len, (ports[i, d] for d in range(4)))))
    placed = {(0, 0): (first, 0)}
    used = {first}

    def frontier():
        domains = {}
        for (r, c), (i, a) in placed.items():
            for w, (dr, dc) in enumerate(D):
                pos = r + dr, c + dc
                d = (w - a) % 4
                if pos in placed:
                    j, b = placed[pos]
                    f = (w + 2 - b) % 4
                    if (ports[i, d] or ports[j, f]) and (j, f) not in mates[i, d]:
                        return
                elif ports[i, d]:
                    choices = {
                        (j, (w + 2 - f) % 4) for j, f in mates[i, d] if j not in used
                    }
                    if pos in domains:
                        choices &= domains[pos]
                    if not choices:
                        return
                    domains[pos] = choices
        if not domains:
            if len(used) == n:
                yield placed.copy()
            return
        pos = min(domains, key=lambda k: len(domains[k]))
        for j, b in sorted(domains[pos]):
            placed[pos] = j, b
            used.add(j)
            yield from frontier()
            del placed[pos]
            used.remove(j)

    yield from frontier()


def stitch(lay, ports, nodes):
    for (r, c), (i, a) in lay.items():
        for w in (1, 2):
            d = (w - a) % 4
            if not ports[i, d]:
                continue
            dr, dc = D[w]
            j, b = lay[r + dr, c + dc]
            f = (w + 2 - b) % 4
            for x, y in zip(ports[i, d], reversed(ports[j, f])):
                yield nodes[i, d, x], nodes[j, f, y]


def groups(size, links, heads, outlet, joins):
    marks = {v: k for k, v in enumerate(sorted(v for pair in joins for v in pair), 1)}
    # Both lists of marks follow file, row and column order before assembly.
    alternatives = {tuple(sorted([marks[a], marks[b]])) for a, b in joins}
    adj = [[] for _ in range(size)]
    for i, j in links:
        adj[i].append(j)
        adj[j].append(i)
    # Iterative DFS. A bridge is a cut below which no descendant reaches
    # the parent or an ancestor. Bit sets track the inlets on that side.
    order = [-1] * size
    low = [size] * size
    bits = [0] * size
    for j, k in enumerate(heads):
        bits[k] = 1 << j
    order[outlet] = low[outlet] = 0
    stack = [(outlet, -1, iter(adj[outlet]))]
    counter = 1
    sets = set()
    while stack:
        i, p, it = stack[-1]
        j = next(it, None)
        if j is None:
            stack.pop()
            if p != -1:
                if low[i] > order[p]:
                    if bits[i].bit_count() > 1:
                        sets.add(bits[i])
                    if i in marks and p in marks:
                        alternatives.discard(tuple(sorted([marks[i], marks[p]])))
                low[p] = min(low[p], low[i])
                bits[p] |= bits[i]
        elif order[j] == -1:
            order[j] = low[j] = counter
            counter += 1
            stack.append((j, i, iter(adj[j])))
        elif j != p:
            low[i] = min(low[i], order[j])
    assert counter == size, (counter, size)
    return {
        "basins": sorted(
            [i + 1 for i in range(len(heads)) if x >> i & 1] for x in sets
        ),
        "bypasses": sorted([a, b] for a, b in alternatives),
    }


def solve(path):
    n, m, ports, nodes, links, size, heads, outlet = read(path)
    (lay,) = layouts(n, m, ports)
    joins = list(stitch(lay, ports, nodes))
    return groups(size, links + joins, heads, outlet, joins)


if __name__ == "__main__":
    Path(sys.argv[2]).write_text(json.dumps(solve(Path(sys.argv[1]))) + "\n")
