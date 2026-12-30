"""Generate the reference directly from the separately printed running score.
Use sets on a 19 x 19 board and compare entire positions for simple ko."""

import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path

HERE = Path(__file__).resolve().parent


def loc(s):
    return "ABCDEFGHJKLMNOPQRST".index(s[0]) + 21 * int(s[1:])


ALL = {x + 21 * y for y in range(1, 20) for x in range(19)}
NEAR = {a: ALL.intersection({a - 1, a + 1, a - 21, a + 21}) for a in ALL}


def surrounded(pos, friend, foe):
    group = {pos}
    todo = [pos]
    while todo:
        for j in NEAR[todo.pop()]:
            if j in foe or j in group:
                continue
            if j not in friend:
                return set()
            group.add(j)
            todo.append(j)
    return group


def place(board, pos):
    me, opp = board
    if pos in me or pos in opp:
        return
    us = me | {pos}
    dead = set()
    for p in NEAR[pos] & opp:
        dead.update(surrounded(p, opp, us))
    them = opp - dead
    if surrounded(pos, us, them):
        return
    return them, us


def census(score):
    truth = (frozenset(), frozenset())
    states = {(truth, None): Counter({frozenset(): 1})}
    seen = set()
    extra = []
    for n, p in enumerate(score, 1):
        truth = place(truth, p)
        assert truth is not None
        is_repeat = p in seen
        if is_repeat:
            extra.append(n)
        nxt = defaultdict(Counter)
        for (current, previous), counts in states.items():
            choices = seen - current[0] - current[1] if is_repeat else (p,)
            for k in choices:
                trial = place(current, k)
                if trial is None or trial == previous:
                    continue
                # An immediate return is possible only following a one-stone capture.
                track = current if len(current[1]) - len(trial[0]) == 1 else None
                data = nxt[trial, track]
                for labels, multiplicity in counts.items():
                    data[labels if k == p else labels | {n}] += multiplicity
        states = nxt
        seen.add(p)
    rivals = Counter()
    for (cur, prev), counter in states.items():
        if cur == truth:
            rivals.update(counter)
    assert rivals[frozenset()] == 1
    for size in range(len(extra) + 1):
        keys = [
            list(choice)
            for choice in combinations(extra, size)
            if all(m.intersection(choice) for m in rivals if m)
        ]
        if keys:
            break
    return dict(
        histories=sum(sum(c.values()) for c in states.values()),
        matching=sum(rivals.values()),
        keys=keys,
    )


if __name__ == "__main__":
    score = [loc(s) for s in (HERE / "score18.txt").read_text().split()]
    assert len(score) == 256
    Path(sys.argv[1]).write_text(json.dumps(census(score)) + "\n")
