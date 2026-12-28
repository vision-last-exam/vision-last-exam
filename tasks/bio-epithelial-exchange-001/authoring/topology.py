"""Read and certify a simple cycle of neighbors in a corrected contact graph."""
from extract import pair


def ring(a, links, graph, clean):
    if a not in clean:
        return "center", None, None
    neighbors = links[a]
    if len(neighbors) < 3 or not neighbors <= clean:
        return "neighbors", None, None
    rim = {c: links[c] & neighbors for c in neighbors}
    if any(len(ds) != 2 for ds in rim.values()):
        return "degree", None, None
    start = next(iter(rim))
    seen, stack = set(), [start]
    while stack:
        c = stack.pop()
        if c not in seen:
            seen.add(c)
            stack.extend(rim[c] - seen)
    if seen != neighbors:
        return "cycle", None, None

    triples = []
    weakest = min(graph[pair(a,c)] for c in neighbors)
    for c,ds in rim.items():
        for d in ds:
            if c >= d:
                continue
            other = (links[c] & links[d]) - {a}
            if len(other) != 1:
                return "ambiguous", None, None
            b, = other
            if b in neighbors or b not in clean:
                return "opposite", None, None
            triples.append([c,d,b])
            weakest = min(weakest, graph[(c,d)], graph[pair(b,c)], graph[pair(b,d)])
    assert len(triples) == len(neighbors)
    return "accepted", sorted(triples), weakest
