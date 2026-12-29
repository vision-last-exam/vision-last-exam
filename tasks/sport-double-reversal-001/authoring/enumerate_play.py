"""Enumerate matchings at or above 50 px, including the 60 px task cutoff."""
from itertools import combinations
import sys
from pathlib import Path


def eligible_pairs(positions, floor):
    white = sorted(n for n in positions if n.startswith("W"))
    blue = sorted(n for n in positions if n.startswith("B"))
    edges = [(w, b, [x - y for x, y in zip(positions[w], positions[b])])
             for w in white for b in blue]
    for times in combinations(range(51), 3):
        a, b, c = times
        eligible = []
        for w, v, gaps in edges:
            i, j = gaps[a], gaps[b]
            if i*j >= 0 or min(abs(i), abs(j)) < 50*floor:
                continue
            hold = gaps[c:c+10]
            if all(i*k > 0 and abs(k) >= 50*floor for k in hold):
                eligible.append((w, v, (i, j, *hold)))
        if len(eligible) >= 4:
            yield times, eligible


def candidates(positions, floor=50):
    for times, eligible in eligible_pairs(positions, floor):
        for matching in combinations(eligible, 4):
            if len({r[0] for r in matching}) == len({r[1] for r in matching}) == 4:
                score = min(abs(v) for _, _, g in matching for v in g)
                yield score, times, matching


if __name__ == "__main__":
    from rebuild import extract
    if len(sys.argv) != 2:
        sys.exit("Usage: python authoring/enumerate_play.py SOURCE")
    _, tracks = extract(Path(sys.argv[1]))
    positions = {n: a[::25] for n, a in tracks["rolling"].items()}
    hits = sorted(candidates(positions), reverse=True)
    def pairs(hit):
        return tuple((w, b) for w, b, _ in hit[2])
    valid = [r for r in hits if r[0] >= 3000]
    # A triple with four individually valid pairs can still reuse a player.
    options = {t: {(w, b) for w, b, _ in edges}
               for t, edges in eligible_pairs(positions, 60)}
    sizes = {t: len(edges) for t, edges in options.items()}
    legal = {t for _, t, _ in valid}
    blocked = sizes.keys() - legal
    print("Triples with at least four pairs", len(sizes), "blocked by player reuse", len(blocked))
    assert len(blocked) == 68 and all(sizes[t] == 4 for t in blocked)
    assert len(legal) == len(valid) == 8 and all(sizes[t] == 5 for t in legal)
    best = pairs(valid[0])
    extras = {pair for t in legal for pair in options[t] - set(best)}
    assert len(set(map(pairs, valid))) == 1 and len(extras) == 1
    print("Individually valid pair excluded from all eight edits", sorted(extras))
    alternative = next(r for r in hits if pairs(r) != best)
    print("Qualifying triples", len(valid), "distinct matchings", len(set(map(pairs, valid))))
    print("Best minimum gap", valid[0][0] / 50, "best different assignment", alternative[0] / 50)
    print("Times", sorted(r[1] for r in valid))
    for w, b, values in next(r[2] for r in valid if r[1] == (23, 36, 44)):
        print(w, b, [v / 50 for v in values])
