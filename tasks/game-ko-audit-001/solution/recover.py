"""Merge replay prefixes sharing a board and a one-move repetition ban."""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

COLS = "ABCDEFGHJKLMNOPQRST"


def decode():
    board = Path(__file__).with_name("plate18.txt").read_text().splitlines()
    notes = {
        78: "J7",
        93: "R10",
        119: "P12",
        122: "P13",
        125: "P12",
        128: "P13",
        131: "P12",
        133: "Q14",
        134: "P13",
        137: "P12",
        140: "P13",
        142: "P12",
        216: "S11",
        253: "S12",
        255: "S11",
    }
    cells = {
        int(i): COLS[x] + str(19 - y)
        for y, line in enumerate(board)
        for x, i in enumerate(line.split())
        if i != "."
    }
    assert len(cells) == 241 and set(cells).isdisjoint(notes)
    return [(cells | notes)[i] for i in range(1, 257)]


points = [a + str(b) for a in COLS for b in range(1, 20)]


def bit(p):
    return 1 << (COLS.index(p[0]) * 21 + int(p[1:]))


allpts = sum(bit(p) for p in points)


def near(b):
    return (b << 1 | b >> 1 | b << 21 | b >> 21) & allpts


def play(a, b, p):
    if (a | b) & p:
        return
    new = a | p
    adj = near(p) & b
    while adj:
        g = adj & -adj
        while True:
            x = near(g)
            grow = x & b & ~g
            if not grow:
                break
            g |= grow
        if not x & ~(b | new):
            b ^= g
        adj &= ~g
    g = p
    while True:
        x = near(g)
        if x & ~(b | new):
            break
        grow = x & new & ~g
        if not grow:
            return
        g |= grow
    return b, new


def solve(moves):
    seen = 0
    repeat = []
    Q = {(0, 0, 0): Counter({0: 1})}
    truth = (0, 0)
    for n, loc in enumerate(moves, 1):
        p = bit(loc)
        truth = play(*truth, p)
        missing = bool(seen & p)
        flag = 1 << len(repeat)
        if missing:
            repeat.append(n)
        R = defaultdict(Counter)
        for (a, b, ko), history in Q.items():
            options = (seen if missing else p) & ~(a | b | ko)
            while options:
                pos = options & -options
                options -= pos
                pair = play(a, b, pos)
                if pair is None:
                    continue
                y, x = pair
                lost = b ^ y
                ban = (
                    lost if lost.bit_count() == 1 and play(y, x, lost) == (a, b) else 0
                )
                target = R[y, x, ban]
                mismatch = flag if p != pos else 0
                for mask, count in history.items():
                    target[mask | mismatch] += count
        Q = R
        seen |= p
        if missing:
            print("after", n, "states", len(Q))
    total = sum(sum(h.values()) for h in Q.values())
    counts = Counter()
    for (a, b, _), hist in Q.items():
        if (a, b) == truth:
            counts.update(hist)
    assert counts[0] == 1
    sets = []
    from itertools import combinations

    for width in range(len(repeat) + 1):
        for ix in combinations(range(len(repeat)), width):
            mask = sum(1 << i for i in ix)
            if all((mask & other) for other in counts if other):
                sets.append([repeat[i] for i in ix])
        if sets:
            break
    return dict(histories=total, matching=sum(counts.values()), keys=sets)


if __name__ == "__main__":
    result = solve(decode())
    (Path(sys.argv[1]) / "answer.json").write_text(json.dumps(result) + "\n")
